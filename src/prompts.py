"""Shared issue descriptions for human review and future model inputs."""
DESCRIPTIONS = {
    "raullenchai__rapid-mlx-289": "In streamed responses, a single delta can cross a channel boundary. Keep text on either side in its correct channel, including when tokens arrive in batches. This is observed with the Gemma 4 parser.",
    "scikit-learn__scikit-learn-33565": "LinearRegression on large float32 datasets (over 500,000 rows) can yield much larger residual sums of squares than a least-squares fit on the same inputs. Restore numerical accuracy for these cases.",
    "cpp-linter__cpp-linter-hooks-206_interface": "The clang-tidy hook must accept opt-in --fix and forward native -fix-errors unchanged. With either fix option and --jobs or -j, use one serial invocation over all files. Keep existing reporting and parallel behavior without fixes.",
    "raullenchai__rapid-mlx-227": "Migrate the Qwen3 parser to token-level OutputRouter. Recognize explicit start and end markers, implicit opening, and ordinary unmarked output. Route text following an end marker as content.",
    "getmoto__moto-9841": "CloudFormation AWS::KMS::Alias must accept a full key ARN as TargetKeyId as well as a key ID when creating or updating an alias.",
    "pgmpy__pgmpy-3137": "In the stable variant of _build_skeleton, removals during a conditioning level must not change which neighbors are considered for other edges in that level. Preserve the original variant.",
    "agentscope-ai__qwenpaw-3278": "SafeJSONSession must remain usable when a session file contains a valid JSON object followed by extra data after concurrent writes. Recover the valid session state so subsequent requests can proceed."
}


def issue_for(pair, task):
    if pair.get("review"):
        return DESCRIPTIONS[pair["task"]]
    return task["problem_statement"].strip()
