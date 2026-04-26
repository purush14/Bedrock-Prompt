# Bedrock Chat

Interactive CLI chat powered by Amazon Bedrock and Claude.

## Architecture

```mermaid
graph TB
    subgraph Client["Client Layer"]
        User[👤 User]
        CLI[prompt_chat.py<br/>Interactive CLI]
    end

    subgraph AWS["AWS Cloud"]
        subgraph Auth["Authentication"]
            STS[AWS STS]
            Creds[AWS Credentials<br/>SSO / IAM]
        end
        subgraph Bedrock["Amazon Bedrock"]
            API[Converse API]
            Discovery[Model Discovery<br/>& Inference Profiles]
            subgraph Models["Foundation Models"]
                Haiku[Claude Haiku]
                Sonnet[Claude Sonnet]
            end
        end
    end

    User <-->|prompt / response| CLI
    CLI -->|authenticate| STS
    Creds -.->|credentials| STS
    CLI -->|list active models| Discovery
    CLI -->|invoke| API
    API --> Haiku
    API --> Sonnet
```

## How It Works

```mermaid
flowchart TD
    A[Start] --> B[Load AWS credentials]
    B --> C{Credentials valid?}
    C -- No --> D[Exit with error]
    C -- Yes --> E[List active Anthropic models]
    E --> F[List inference profiles]
    F --> G[Filter: active + EU preferred]
    G --> H[Select model: Haiku > Sonnet]
    H --> I[Wait for user input]
    I --> J{quit?}
    J -- Yes --> K[Exit]
    J -- No --> L[Send prompt via Converse API]
    L --> M[Print response]
    M --> I
```

- Uses the Bedrock **Converse API** for model invocation
- Auto-detects available active Anthropic models and inference profiles
- Prefers EU inference profiles, then Haiku > Sonnet (cheaper/faster first)
- Filters out legacy models automatically

## Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) package manager
- AWS account with Bedrock model access enabled for Anthropic Claude
- AWS credentials configured (`aws configure` or SSO)

## Setup

```bash
uv sync
```

If using SSO-based credentials, you also need:

```bash
uv add "botocore[crt]" awscrt
```

## Usage

```bash
AWS_PROFILE=your-profile uv run python prompt_chat.py
```

### Environment Variables

| Variable      | Default      | Description              |
|---------------|--------------|--------------------------|
| `AWS_PROFILE` | `default`    | AWS credentials profile  |
| `AWS_REGION`  | `eu-west-1`  | AWS region for Bedrock   |

### Example

```
Bedrock Chat — region: eu-west-1, profile: my-profile
AWS credentials OK.

Available active Anthropic models:
  - anthropic.claude-haiku-4-5-20251001-v1:0
  - anthropic.claude-sonnet-4-20250514-v1:0

Using: eu.anthropic.claude-haiku-4-5-20251001-v1:0

Type your prompt and press Enter. Type 'quit' to exit.

>> What is the capital of France?

The capital of France is Paris.

>> quit
Goodbye!
```
