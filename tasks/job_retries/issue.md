# The nightly report is skipped although the download succeeded

Every night we run `download`, then `convert`, then `report`. The download server is not very
reliable, so `download` may be tried three times.

Last night the first try failed and the second one worked. The summary says:

    download: done (2 attempts)
    convert: skipped
    report: skipped

Nothing after the download was run. On nights when the download works at the first try all
three jobs are done. If the download fails three times it is right that the others are skipped.
