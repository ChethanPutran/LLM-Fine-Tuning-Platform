// The thumbnail of an evaluated image, loaded through the API client (so auth headers apply); a neutral box when
// there is no image or it cannot be loaded.
import { useEffect, useState } from 'react';
import { Box } from '@mui/material';
import { sampleImage } from './api';

export default function SampleThumb({ url, alt, size = 92 }) {
  const [src, setSrc] = useState({ url: null, src: null });

  useEffect(() => {
    if (!url) return undefined;
    let cancelled = false;
    let objectUrl = null;
    sampleImage(url)
      .then((blob) => {
        if (cancelled || !(blob instanceof Blob)) return;
        objectUrl = URL.createObjectURL(blob);
        setSrc({ url, src: objectUrl });
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [url]);

  const shown = src.url === url ? src.src : null;
  return shown
    ? <Box component="img" src={shown} alt={alt} sx={{ width: size, height: Math.round(size * 0.76), objectFit: 'cover', borderRadius: '6px' }} />
    : <Box role="img" aria-label={alt} sx={{ width: size, height: Math.round(size * 0.76), borderRadius: '6px', bgcolor: 'action.hover' }} />;
}
