# BUGGY: stripping thinking blocks from the history changes the cached prefix,
# and inside the current tool-use turn it can make the request fail with HTTP 400
for message in history:
    if message["role"] == "assistant":
        # Stripping thinking block to save space!
        message["content"] = [c for c in message["content"] if c["type"] != "thinking"]
