# Modified synthetic fixture

`synthetic-autoopen.doc` derives from Apache POI `test-data/document/SimpleMacro.doc`, commit d3668ff1208993a6d56305b6a089b415532372f5. Apache Software Foundation attribution, LICENSE and NOTICE are retained in third-party/. See provenance.json there for immutable URL, size, Git blob and SHA256. POI/JVM were not installed.

The repository replaced Module1 compressed source with its own AutoOpen canary, which only writes `VBA_RAN` to `/work/m.txt` in the disposable test sandbox. CFB file length, source offset and other streams are preserved; directory stream size is adjusted. Original VBA compiled cache remains. This fixture is intended to test LibreOffice VBA source import, never Microsoft Word execution or source/p-code equivalence. Upstream fixture is preserved separately.
