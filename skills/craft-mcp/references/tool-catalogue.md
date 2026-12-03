# MCP Tool Catalogue (Craft 5.12.5) [5.12+]

Every capability core Craft registers, derived from the `#[McpTool]`, `#[McpResource]`, `#[McpResourceTemplate]` and `#[McpPrompt]` attributes in [`src/mcp/capabilities/`](https://github.com/craftcms/cms/tree/5.12.5/src/mcp/capabilities). 72 tools in total [5.12.5+]: 70 on the authenticated and stdio servers, plus the 2 public-only tools. Before 5.12.5: 71 and 69, without `nested_entries_move`.

Tool names are snake_case [changed 5.12.1]. Before 5.12.1 they were dot-separated (elements, then a dot, then list) and some clients rejected or renamed them; update notes, prompts and allowlists that use the old names. Resource and prompt names keep their hyphens (`craft-sites`, `audit-content-model`).

Ask the server rather than this list when it matters: `info_get` returns the live instructions, `tools/list` the tools this user and token can see (paginated, 50 per page).

## Contents

- [Legend](#legend)
- [Content tools](#content-tools)
- [Matrix writes](#matrix-writes)
- [Assets and uploads](#assets-and-uploads)
- [Schema and configuration](#schema-and-configuration)
- [System tools](#system-tools)
- [Users and permissions](#users-and-permissions)
- [Public server tools](#public-server-tools)
- [Resources and prompts](#resources-and-prompts)
- [Behaviour notes](#behaviour-notes)

## Legend

| Column | Meaning |
|---|---|
| Scope | Minimum OAuth level on HTTP: `admin` for any tool with an `Admin` or `AdminChanges` gate, whatever its `readOnlyHint`; otherwise `read` (`readOnlyHint: true`) or `write` |
| Gate | `Admin` = `#[RequiresAdmin]`; `AdminChanges` = `#[RequiresAdminChanges]` (admin and `allowAdminChanges`, so gone on production); a permission handle = `#[RequiresPermission]`; blank = any user, with record-level checks inside |

## Content Tools

| Tool | Scope | Gate | Does |
|---|---|---|---|
| `info_get` | read | `accessCp` | Craft info and full MCP instructions; clients should call it first |
| `elements_schema` | read | `accessCp` | Criteria, attributes and duplication modes for an element type |
| `elements_list` | read | | List entries, assets, users or addresses |
| `elements_get` | read | | One element by ID or UID (a saved draft's own ID loads the draft) |
| `elements_field_schema` | read | | Writable custom-field JSON Schema for an element or a new one |
| `elements_validate` | read | | Validate under live rules without saving |
| `elements_create` | write | | Create an element; `asUnpublishedDraft` for entries; returns the saved Matrix fields' nested entries [5.12.5+] |
| `elements_update` | write | | Update an element or a saved draft; returns the saved Matrix fields' nested entries [5.12.5+] |
| `elements_delete` | write | | Soft delete unless `hardDelete` |
| `elements_restore` | write | | Restore a soft-deleted element |
| `elements_duplicate` | write | | Duplicate as independent content |
| `search_query` | read | | Craft search syntax across element types |
| `drafts_list` | read | | Drafts of an element |
| `drafts_create` | write | | Draft of an existing element |
| `drafts_apply` | write | | Apply a draft |
| `drafts_delete` | write | | Delete a draft |
| `revisions_list` | read | | Revisions of an element |
| `revisions_get` | read | | One revision |
| `revisions_apply` | write | | Revert to a revision |
| `structures_move_element` | write | | Move an element within a structure |
| `nested_entries_move` | write | | Move a nested entry within its Matrix field or into another owner's Matrix field [5.12.5+] |
| `preferences_get` | read | `accessCp` | The user's CP language and formatting locale |
| `preferences_update` | write | `accessCp` | Change them |

## Matrix Writes [5.12+]

Source: [`src/mcp/schema/CustomFieldSchema.php`](https://github.com/craftcms/cms/blob/5.12.5/src/mcp/schema/CustomFieldSchema.php), [`src/mcp/capabilities/Entries.php`](https://github.com/craftcms/cms/blob/5.12.5/src/mcp/capabilities/Entries.php).

A Matrix value in `elements_create` / `elements_update` has `entries` (keyed by existing ID, by `uid:<uid>`, or by any other key for a new entry; read `elements_field_schema` for the exact shape), `sortOrder` and `delete`. The same rules apply inside nested Matrix fields.

- [changed 5.12.5] Entries are deleted only when the field's `delete` lists them. A `sortOrder` must list every existing entry not in `delete` plus every new key; the call fails naming what's missing, and an ID can't be in both. Omit `sortOrder` to keep existing entries and add new ones after them in `entries` order. Before 5.12.5: existing entries left out of `sortOrder` were deleted without an error, so always send the full list there. The GraphQL API keeps the old semantics.
- [5.12.5+] The create and update results include the saved Matrix fields' nested entries as summaries, with the IDs of new entries and of a draft's copies. Before 5.12.5: read the element again to get them.
- A draft shares nested entries with its canonical entry until the draft changes them: updating or deleting one by its own ID changes the live entry. To change only the draft, update the draft's Matrix field.
- [5.12.5+] `nested_entries_move` takes `id`, `ownerId`, optional `toOwnerId`, `toField`, `siteId` and `position` (`{"index": 0}`, `{"before": <id>}` or `{"after": <id>}`; default the end). Within one field it only reorders. Into another owner or field it copies the entry with its nested entries and deletes the original, so the entry gets a new ID; the target field must accept its entry type, and the user needs save permission on both owners. It returns `id` and the target field's entries in order. In a draft, pass the draft's ID or the IDs of the draft's own copies. Before 5.12.5: reorder through `sortOrder`, and recreate the entry to move it to another owner.

## Assets and Uploads

| Tool | Scope | Gate | Does |
|---|---|---|---|
| `assets_create` | write | | Create an asset from a file reference into `folderId`, `volumeId`, or an Assets field's default location (`fieldId` + `elementId`) [5.12.1+] |
| `assets_replace` | write | | Replace an asset's file, keeping ID and references |
| `assets_upload_url` | write | | Single-use upload URL for a local or large file [5.12.1+] |
| `assets_transform_url` | read | | Transformed URL by handle or inline params |
| `asset_folders_list` | read | | Folders; `criteria.parentId: null` lists volume roots [5.12.1+] |
| `asset_folders_get` | read | | One folder |
| `asset_folders_create` | write | | Create a folder |
| `asset_folders_update` | write | | Rename a folder |
| `asset_folders_delete` | write | | Permanently delete a folder, subfolders and their asset records (not restorable) |

File references for `assets_create` / `assets_replace` [changed 5.12.1]: an HTTPS download URL (private-network addresses rejected, every redirect hop re-checked, up to 3 redirects, no `file_id` needed any more), base64 data, a local absolute path (stdio only), or an `upload_id` from `assets_upload_url`. Before 5.12.1: download URLs only.

`assets_upload_url` returns `upload_id`, `upload_url`, `method`, `expires_at` (15 minutes) and `max_size`. PUT the raw bytes to `upload_url` (it carries a single-use token, so it works without the bearer token and while offline), then pass `upload_id`. Over stdio the URL is built from the site's base URL, which must be absolute. Upload URLs answer with JSON errors [5.12.2+] and work on load-balanced sites [5.12.2+]; before 5.12.2 an upload could land on a different node than the tool call. Asset URLs in tool results are absolute [5.12.2+].

## Schema and Configuration

Configuration types: `sections`, `entry-types`, `fields`, `volumes`, `sites`, `site-groups`, `user-groups`, `image-transforms`, `routes`.

| Tool | Scope | Gate | Does |
|---|---|---|---|
| `configuration_schema` | admin | Admin | Types, operations and input schemas |
| `configuration_list` | admin | Admin | Records of one type, each with its `revision` [5.12.1+] |
| `configuration_get` | admin | Admin | One record with its `revision` [5.12.1+] |
| `configuration_create` | admin | AdminChanges | Create a record |
| `configuration_update` | admin | AdminChanges | Update supplied attributes; `expectedRevision` [5.12.1+] |
| `configuration_delete` | admin | AdminChanges | Delete with the type's content effects; `expectedRevision` [5.12.1+] |
| `users_field_layout_get` | admin | Admin | User field layout |
| `users_field_layout_update` | admin | AdminChanges | Update it |
| `addresses_field_layout_get` | admin | Admin | Address field layout |
| `addresses_field_layout_update` | admin | AdminChanges | Update it |
| `content_model_audit` | admin | Admin | Unused fields and entry types, empty sections, duplicate field candidates, images missing alt text |

**`expectedRevision`** [5.12.1+]: pass the `revision` you last read or wrote to `configuration_update` / `configuration_delete`. If the record changed since, nothing is changed and the call fails; read again and redo the change. Without it, newer changes can be overwritten. Writes go through project config like CP edits, so commit the resulting `config/project/` YAML.

## System Tools

| Tool | Scope | Gate | Does |
|---|---|---|---|
| `project_config_get` | admin | Admin | A loaded or external project config value |
| `project_config_status` | admin | Admin | Pending YAML changes and write issues |
| `project_config_diff` | admin | Admin | Diff of pending YAML changes (sensitive values redacted) |
| `project_config_apply` | admin | AdminChanges | Apply YAML to the database |
| `project_config_write` | admin | AdminChanges | Write loaded config to YAML, overwriting files |
| `project_config_rebuild` | admin | Admin | Rebuild from the database (not gated on `allowAdminChanges`) |
| `plugins_list` | admin | Admin | Plugins, versions, license and update status |
| `plugins_install` | admin | AdminChanges | Install a Composer-installed plugin |
| `plugins_enable` | admin | AdminChanges | Enable a plugin |
| `plugins_disable` | admin | AdminChanges | Disable a plugin |
| `plugins_uninstall` | admin | AdminChanges | Uninstall, removing its data |
| `system_status_get` | admin | Admin | Whether the system is live |
| `system_status_enable` | admin | AdminChanges | Turn the system on |
| `system_status_disable` | admin | AdminChanges | Turn it off |
| `caches_list` | read | `utility:clear-caches` | Clearable caches |
| `caches_clear` | write | `utility:clear-caches` | Clear some or all caches |
| `queue_status` | read | `utility:queue-manager` | Jobs with status and progress |
| `queue_run` | write | `utility:queue-manager` | Run waiting jobs for up to `maxSeconds` |
| `queue_retry_all` | write | `utility:queue-manager` | Retry failed jobs |
| `queue_release_all` | write | `utility:queue-manager` | Remove waiting and failed jobs |

## Users and Permissions

All need `assignUserPermissions`.

| Tool | Scope | Extra gate | Does |
|---|---|---|---|
| `user_permissions_list` | read | | Known permissions by category |
| `user_permissions_user_get` | read | | Effective permissions plus `directPermissions` |
| `user_permissions_group_get` | read | | A group's permissions |
| `user_permissions_user_set` | write | | Replace a user's direct permissions (send the full list) |
| `user_permissions_user_update` | write | | Add and remove specific direct permissions [5.12.1+] |
| `user_permissions_group_set` | admin | AdminChanges | Replace a group's permissions |
| `user_permissions_group_update` | admin | AdminChanges | Add and remove specific group permissions [5.12.1+] |

Prefer the `_update` tools: `_set` replaces the whole list. The permission tools reject unknown permissions [changed 5.12.1]; before 5.12.1 they ignored them, and saving over stdio could drop permissions that weren't registered in that request.

## Public Server Tools

Only on the public server, and only once approved in Settings → MCP:

| Tool | Does |
|---|---|
| `craft_context_get` | Approved query types, criteria, sites, sections, volumes, user groups and element types |
| `craft_query` | Query approved element types with element query criteria; 25 results by default, max 100 |

## Resources and Prompts

| Name | URI | Gate |
|---|---|---|
| `craft-sites`, `craft-sites-get` | `craft://sites`, `craft://sites/{site}` | Admin |
| `craft-sections`, `craft-sections-get` | `craft://sections`, `craft://sections/{section}` | Admin |
| `craft-entry-types`, `craft-entry-types-get` | `craft://entry-types`, `craft://entry-types/{entryType}` | Admin |
| `craft-entry-types-field-layout` | `craft://field-layouts/entry-types/{entryType}` | Admin |
| `craft-fields`, `craft-fields-get` | `craft://fields`, `craft://fields/{field}` | Admin |
| `craft-user-groups`, `craft-user-groups-get` | `craft://user-groups`, `craft://user-groups/{group}` | Admin |
| `craft-user-permissions` | `craft://user-permissions` | `assignUserPermissions` |
| `craft-element-types`, `craft-element-types-get` | `craft://element-types`, `craft://element-types/{type}` | `accessCp` |
| `craft-entries-get` | `craft://entries/{id}/sites/{siteId}` | |
| `craft-assets-get` | `craft://assets/{id}/sites/{siteId}` | |
| `craft-addresses-get` | `craft://addresses/{id}/sites/{siteId}` | |
| `craft-users-get` | `craft://users/{user}` | `viewUsers` |
| Prompt `audit-content-model` | | Admin |

Resources and prompts need `mcp:read` on HTTP; `Admin`-gated ones need `mcp:admin`.

## Behaviour Notes

- **`fields` argument** on list/get tools: `null` returns all non-nested custom fields [5.12.1+]; dot paths such as `blocks.innerBlocks` include nested elements' fields as summaries [5.12.1+]; `addresses` returns users' addresses [5.12.1+].
- Nested summaries are `{type, id, status}` plus `title` and `entryType` (the entry type handle) [5.12.5+]. A summary partway along a dot path (the columns in `sections.columns.blocks`) also carries its non-nested fields and the next level, so one call reads the tree [5.12.5+].
- [changed 5.12.5] `elements_list` filtered by `ownerId`, `owner`, `primaryOwnerId` or `primaryOwner` without an `orderBy` returns nested entries in field order, as the CP shows them. Before 5.12.5: by ID.
- [changed 5.12.5] `elements_list`, `search_query`, `drafts_list` and `revisions_list` drop query-builder criteria (`select`, `where`, `groupBy` and the like). `orderBy` must be column names, each with an optional `asc` or `desc` (`"postDate desc, id"`), or the call fails; `with` takes only a list of handles.
- [5.12.5+] Field layouts written through MCP (`users_field_layout_update`, `addresses_field_layout_update`, and entry type and volume layouts through `configuration_create` / `configuration_update`) keep the element type's mandatory fields. Before 5.12.5 a layout could be saved without them; read the layout back after writing it.
- Only fields the element's field layout conditions show are returned or writable.
- `postDate` and `expiryDate` can be set [5.12.1+]; CKEditor values aren't empty arrays any more [5.12.1+].
- Tools that declare an `outputSchema` fail if their structured result doesn't match it (`mcp/sdk` 0.9) [5.12.1+].
- Only sensitive settings are redacted, not all field and project config settings [changed 5.12.1].
- Categories, tags and global sets aren't exposed.
