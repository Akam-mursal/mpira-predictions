import { useState } from 'react';
import { Globe } from './icons.jsx';

const FLAGS = {
  england: 'gb-eng',
  scotland: 'gb-sct',
  spain: 'es',
  italy: 'it',
  germany: 'de',
  france: 'fr',
  netherlands: 'nl',
  portugal: 'pt',
  belgium: 'be',
  turkey: 'tr',
  türkiye: 'tr',
  greece: 'gr',
  austria: 'at',
  denmark: 'dk',
  finland: 'fi',
  ireland: 'ie',
  norway: 'no',
  poland: 'pl',
  romania: 'ro',
  sweden: 'se',
  switzerland: 'ch',
  russia: 'ru',
  brazil: 'br',
  argentina: 'ar',
  usa: 'us',
  'united states': 'us',
  mexico: 'mx',
  colombia: 'co',
  chile: 'cl',
  peru: 'pe',
  ecuador: 'ec',
  'saudi arabia': 'sa',
  japan: 'jp',
  china: 'cn',
  india: 'in',
  australia: 'au',
  'south africa': 'za',
  tunisia: 'tn',
  egypt: 'eg',
  oman: 'om',
  zambia: 'zm',
  kenya: 'ke',
  uganda: 'ug',
  nigeria: 'ng',
  ghana: 'gh',
  tanzania: 'tz',
};

/** A provider-country flag image with an accessible fallback when unavailable. */
export default function LeagueFlag({ country, size = 20 }) {
  const code = FLAGS[country?.trim().toLocaleLowerCase()];
  const src = code ? `https://flagcdn.com/${code}.svg` : null;
  const [failedSrc, setFailedSrc] = useState(null);

  if (!src || failedSrc === src) {
    return (
      <span className="flag-fallback" role="img" aria-label={`Flag unavailable for ${country || 'this competition'}`}>
        <Globe size={size} />
      </span>
    );
  }
  return (
    <img className="league-flag" src={src} width={size} height={Math.round(size * 0.7)}
      alt={`Flag of ${country}`} loading="lazy" decoding="async" referrerPolicy="no-referrer"
      onError={() => setFailedSrc(src)} />
  );
}
