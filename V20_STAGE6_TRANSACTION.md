# Offline transaction safety
- Every new run invalidates the previous receipt under the workspace lock before the initial guard.
- JSON writes flush data and directory metadata; failed serialization cleans temporary files.
- The receipt verifier requires a complete ordered step manifest and verifies every report hash under the lock. RUNNING and FAILED are rejected.
- GitHub acceptance artifacts are uploaded only on success; failure receipt is diagnostic only.
- 436 main + 8 Mersin + 13 V19 tests passed. Full new chain timed out; partial receipt is not accepted. Production remains disabled.
- This is fail-closed acceptance, not multi-file atomic rollback. Legacy direct writers and live production/panel integration remain open.
