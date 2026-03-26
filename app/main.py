import argparse
import os
import subprocess
import sys
import json

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    model = "anthropic/claude-haiku-4.5"
    messages = [{"role": "user", "content": args.p}]
    tools = [
        {
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path to the file to read",
                        }
                    },
                    "required": ["file_path"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path of the file to write to",
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write to the file",
                        },
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute a shell command",
                "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "The command to execute",
                        }
                    },
                },
            },
        },
    ]

    while True:
        chat = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
        )

        message = chat.choices[0].message

        messages.append(message)

        if message.tool_calls:
            for tool_call in message.tool_calls:
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": function_list[tool_call.function.name](
                            tool_call.function.arguments
                        ),
                    }
                )
        else:
            print(message.content)
            break


def read_file(args):
    args = json.loads(args)
    with open(args["file_path"]) as file:
        return file.read()


def write_file(args):
    args = json.loads(args)
    with open(args["file_path"], "w") as file:
        file.write(args["content"])
    return f"Wrote {args['content']} to {args['file_path']}"


def run_bash(args):
    args = json.loads(args)
    command: str = args["command"]
    result = subprocess.run(command.split(), capture_output=True)
    return result.stdout.decode()


function_list = {"Read": read_file, "Write": write_file, "Bash": run_bash}


if __name__ == "__main__":
    main()