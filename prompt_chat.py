"""Interactive chat script using Amazon Bedrock Converse API."""

import os
import sys

import boto3


def get_bedrock_response(
    prompt_text: str,
    client,
    model_id: str = "eu.anthropic.claude-haiku-4-5-20251001-v1:0",
) -> str:
    """Send a prompt to Amazon Bedrock and return the response."""
    response = client.converse(
        modelId=model_id,
        messages=[
            {
                "role": "user",
                "content": [{"text": prompt_text}],
            }
        ],
        inferenceConfig={"maxTokens": 1024},
    )

    return response["output"]["message"]["content"][0]["text"]


def main() -> None:
    """Run the interactive prompt loop."""
    region = os.environ.get("AWS_REGION", "eu-west-1")
    profile = os.environ.get("AWS_PROFILE")

    print(f"Bedrock Chat — region: {region}, profile: {profile or 'default'}")

    try:
        session = boto3.Session(profile_name=profile, region_name=region)
        client = session.client("bedrock-runtime")
        # Quick credential check
        session.client("sts").get_caller_identity()
        print("AWS credentials OK.")
    except Exception as e:
        print(f"\nAWS credential error: {e}")
        print("Set AWS_PROFILE and/or AWS_REGION env vars and try again.")
        sys.exit(1)

    # List available Claude models and find a working inference profile
    try:
        bedrock_client = session.client("bedrock")
        models = bedrock_client.list_foundation_models(
            byProvider="Anthropic"
        )["modelSummaries"]
        active_models = [
            m["modelId"] for m in models
            if m.get("modelLifecycle", {}).get("status") == "ACTIVE"
        ]

        # Get inference profiles (required for newer models)
        profiles = bedrock_client.list_inference_profiles()["inferenceProfileSummaries"]
        profile_ids = [p["inferenceProfileId"] for p in profiles]

        # Build a set of active model IDs to filter profiles
        active_model_ids = set(active_models)

        if active_models:
            print(f"\nAvailable active Anthropic models:")
            for m in active_models[:15]:
                print(f"  - {m}")

        if profile_ids:
            print(f"\nAvailable inference profiles:")
            anthropic_profiles = [p["inferenceProfileId"] for p in profiles if "anthropic" in p["inferenceProfileId"] or "claude" in p["inferenceProfileId"]]

            # Filter to only profiles whose underlying model is ACTIVE
            active_profiles = []
            for pid in anthropic_profiles:
                # Profile IDs look like "eu.anthropic.claude-3-5-sonnet-20241022-v2:0"
                # The base model ID is the part after the region prefix
                base_id = pid.split(".", 1)[1] if "." in pid else pid
                if base_id in active_model_ids:
                    active_profiles.append(pid)

            for p in active_profiles[:15]:
                print(f"  - {p}")

            # Prefer EU inference profiles, then Haiku > Sonnet (cheaper/faster first)
            eu_profiles = [p for p in active_profiles if p.startswith("eu.")]
            search_list = eu_profiles if eu_profiles else active_profiles
            preferred = ["haiku", "sonnet"]
            model_id = search_list[0] if search_list else (active_profiles[0] if active_profiles else anthropic_profiles[0])
            for pref in preferred:
                match = [p for p in search_list if pref in p]
                if match:
                    model_id = match[0]
                    break
        else:
            model_id = "eu.anthropic.claude-3-5-sonnet-20241022-v2:0"

        print(f"\nUsing: {model_id}\n")
    except Exception as e:
        model_id = "eu.anthropic.claude-3-5-sonnet-20241022-v2:0"
        print(f"\nCould not list models ({e}). Trying: {model_id}\n")

    print("Type your prompt and press Enter. Type 'quit' to exit.\n")

    while True:
        try:
            user_input = input(">> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            sys.exit(0)

        if user_input.lower() == "quit":
            print("Goodbye!")
            break

        if not user_input:
            continue

        try:
            response = get_bedrock_response(user_input, client, model_id)
            print(f"\n{response}\n")
        except Exception as e:
            print(f"\nError: {e}\n")


if __name__ == "__main__":
    main()
