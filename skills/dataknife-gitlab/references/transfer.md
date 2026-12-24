# GitLab project transfer

REST `POST /projects/:id/transfer` returns 404 even as group Owner (`access_level` 50), with form namespace, JSON body, int id, or path. Do not retry REST. Groups-projects transfer endpoints that 401 are the same class.

Use `glab api graphql` with GIDs (not `projectPath` / `namespacePath` — those args are rejected):

```bash
glab api graphql -f query='mutation { projectTransfer(input: { id: "gid://gitlab/Project/<PID>", namespaceId: "gid://gitlab/Group/<GID>" }) { project { fullPath } errors } }'
glab api "projects/<PID>"   # source of truth for path_with_namespace
```

Mutation `fullPath` often still shows the old path with `errors: []`. Wait a few seconds and GET. A later transfer that says the project is already in this namespace is success.

Archived projects cannot transfer until unarchived:

1. `glab api --method POST projects/<PID>/unarchive`
2. GraphQL `projectTransfer`
3. GET confirms new path
4. `glab api --method POST projects/<PID>/archive` if it should stay archived

Create a subgroup: `glab api --method POST groups -f name=... -f path=... -f parent_id=<dkai group id> -f visibility=public`.

Parse JSON with python3. Do not pass `--jq` to `glab api`. Do not read the token out of `glab config` into a custom HTTP client.

## Delete (only after the user names the rows)

GitLab.com delayed-deletes: first `DELETE /projects/:id` returns 202 and renames to `<slug>-deletion_scheduled-<id>`. GET still 200. Permanent remove needs the **current** `path_with_namespace`:

```bash
glab api --method DELETE "projects/<PID>" -f permanently_remove=true -f full_path="<current path_with_namespace>"
```

GET `projects/<PID>` must then be 404. Do not delete `truenas-csi` unless named. Keep GitHub archives.
