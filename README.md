# Vxpipe coding agent skills

Each directory under `skills/` is a portable skill. Install [vxpipe-flow-editor](skills/vxpipe-flow-editor/SKILL.md) to create and edit voice flows with Platform MCP.

For Codex, run this from the repository root for a first install.

```sh
mkdir -p "$HOME/.agents/skills"
cp -R skills/vxpipe-flow-editor "$HOME/.agents/skills/"
codex mcp add vxpipe --url https://YOUR_HOST/mcp
codex mcp login vxpipe
```

Replace YOUR_HOST with the Vxpipe installation. Skip registration if the connection exists. Review the tenant and permissions on the consent screen. Start a fresh session and invoke `$vxpipe-flow-editor`. Other agents can install the complete directory in their supported skills location. Python 3 is optional for the local prompt binding helper.

Read [Platform MCP](https://vxpipe.com/en/docs/usage/platform-mcp/) for permissions and available lookups. The [Library QA diagnostic](https://github.com/vxpipe/vxpipe/tree/qa/library-server-sample) stays with its sample because it requires a specific test host.

## Release a skill

Each portable skill has its own stable major.minor.patch in `VERSION`. Add one directory per skill with a matching name in `SKILL.md`, a single-line description, and any Markdown references or Python scripts. Bump it whenever the portable files change. Run `python3 -B -m unittest discover test` locally. The [discovery draft](https://github.com/cloudflare/agent-skills-discovery-rfc) schema version is independent.

On pushes to main, the release workflow runs `bin/publish-skills --all skills`. This is a publishing command that uses GitHub CLI and GITHUB_SHA. It discovers each immediate subdirectory containing SKILL.md and creates one public release per skill, such as `skills-vxpipe-flow-editor-v1.0.0` on vxpipe/skills with one packaged asset. It reuses existing releases only after checking the exact downloaded bytes. Never edit a released asset or reuse a tag. Repository-wide immutability is optional and the publisher never enables it.

Once every download passes verification, the workflow updates `releases.json` in this repository. The website independently downloads the public asset without credentials, verifies SHA-256, then generates the index and catalogue from the same metadata. Only a successful build reaches the website branch in one fast-forward push. If a download or build fails, fix the problem and rerun the affected workflow. An unchanged verified release can be reused. For a conflicting or damaged release, investigate and cut a new version. Do not delete older downloads.

After deployment, request `/.well-known/agent-skills/index.json` with the previous ETag, follow the GitHub download redirects and compare the SHA-256 with the index. Check the original pinned URL and the catalogue at `/docs/skills` too.
