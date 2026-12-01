#!/bin/bash
# PostToolUse hook: format a file with Prettier after Claude edits or writes it.
# Claude Code sends the event as JSON on stdin. The file path is in .tool_input.file_path.
# ($CLAUDE_FILE_PATH is not set for hooks, so the workshop command does nothing.)

FILE=$(jq -r '.tool_input.file_path // empty')

# Only format client files that Prettier understands. Prettier runs from client/,
# so it uses client/.prettierrc and the Prettier version in client/package.json.
case "$FILE" in
  "$CLAUDE_PROJECT_DIR"/client/*.js|"$CLAUDE_PROJECT_DIR"/client/*.vue|"$CLAUDE_PROJECT_DIR"/client/*.css|"$CLAUDE_PROJECT_DIR"/client/*.json)
    cd "$CLAUDE_PROJECT_DIR/client" && npx --no-install prettier --write "$FILE" >/dev/null 2>&1
    ;;
esac

# Never block the tool call.
exit 0
