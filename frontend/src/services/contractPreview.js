// Contract preview (d21) is gone: a planned endpoint answers 501 and a screen shows no data for it (see
// components/ui/ComingSoon). The platform no longer builds data from the API's examples, so nothing is ever preview
// data. `isPreview` stays, always false, until the screens that still import it are cleaned up (TODO.md).

/** Always false: no screen displays contract example data any more. */
export const isPreview = () => false;
