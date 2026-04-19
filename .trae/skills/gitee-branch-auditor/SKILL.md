---
name: "gitee-branch-auditor"
description: "Audits a Gitee repo’s branches/tags via MCP Gitee. Invoke when users ask to review repository state, list branches/tags, or before release/cleanup."
---

# Gitee Branch Auditor

Purpose
- Provide a quick, actionable audit of a Gitee repository’s branches and tags using the MCP “Gitee” server.

Inputs
- owner: Gitee namespace/organization (e.g., vibe-coding-2026-3)
- repo: Repository name (e.g., vibe-code-gy)
- optional: branch naming conventions (e.g., main, develop, feature/*, hotfix/*, release/*)

Checklist
- Verify MCP “Gitee” server is available.
- List branches and identify:
  - default branch existence (main or master)
  - long-lived branches (develop)
  - stale branches (no recent commits over N days, default 30)
  - naming policy violations
- List tags and identify:
  - semantic version tags (vX.Y.Z)
  - latest release tag
  - pre-release tags (rc, beta, alpha)
- Summarize risks and propose actions (delete stale, protect main, cut release).

Workflow
1) Confirm server: Ensure the MCP server named “Gitee” is connected/ready.
2) Collect data:
   - Use available MCP methods to fetch:
     - Repository details (default branch)
     - Branch list (with commit dates/SHAs if provided)
     - Tag list (names and creation dates if provided)
3) Analyze:
   - Check for presence of main/master; if both exist, flag duplication.
   - Flag branches with last commit older than 30 days as “stale”.
   - Validate naming: allow main/master, develop, feature/*, hotfix/*, release/*.
   - Detect latest semver tag (vX.Y.Z); compare with default branch head.
4) Report:
   - Produce a concise summary:
     - Branch counts by category (protected, long-lived, feature, hotfix, release, other)
     - Stale branches list with last-commit date
     - Tag overview with latest stable and pre-release
   - Recommend next steps (e.g., remove stale, merge/rebase, create release tag).

Output Format
- Title: “Gitee Audit: <owner>/<repo>”
- Sections:
  - Server Status
  - Branch Summary
  - Stale Branches (if any)
  - Tags Summary
  - Recommendations

Example Prompt
“Audit the Gitee repository:
 owner: vibe-coding-2026-3
 repo: vibe-code-gy
 Conventions: main, develop, feature/*, hotfix/*, release/*.
 Return a concise report and cleanup recommendations.”

Notes
- If MCP responses omit dates, skip stale detection and annotate the limitation.
- Keep the report under 300 words when possible. 
