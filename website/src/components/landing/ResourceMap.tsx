import React, {type CSSProperties, type ReactNode} from 'react';
import useBaseUrl from '@docusaurus/useBaseUrl';
import styles from './landing.module.css';

/**
 * Sample account of the landing page. `lines` is how the resource map draws a
 * service: shortening lines, like the inventory lines in the logo. The counts
 * in the Summary sheet are the sums of these lines, so the map and the sheet
 * always show the same resources. `at` is the first cell [column, row].
 */
type Service = {name: string; lines: number[]; at: [number, number]};
const SERVICES: Service[] = [
  {name: 'EC2', lines: [6, 5, 3], at: [2, 3]},
  {name: 'Lambda', lines: [3, 2, 1], at: [10, 3]},
  {name: 'RDS', lines: [2, 1], at: [2, 8]},
  {name: 'S3', lines: [4, 3, 2], at: [5, 8]},
  {name: 'VPC', lines: [4, 3, 1], at: [10, 8]},
];
// S3 cells [service:line:position] with an empty Owner tag: one connected cluster
const UNTAGGED = new Set(['S3:0:2', 'S3:0:3', 'S3:1:1', 'S3:1:2']);

const total = (s: Service): number => s.lines.reduce((n, l) => n + l, 0);
/** [service, resource count], sorted by name like the Summary sheet. */
export const SAMPLE_SUMMARY: [string, number][] = SERVICES.map((s) => [s.name, total(s)]);

const place = ([c, r]: [number, number], x = 0, y = 0): CSSProperties => ({'--c': c + x, '--r': r + y}) as CSSProperties;

/**
 * The picture behind the headline, uncovered once by a scan line on load.
 * Dark theme: the artwork, on a CSS lattice that stays if the file does not
 * load. Light theme: the same idea drawn in CSS, one cell per sample resource,
 * vermilion for an empty Owner tag. Decorative, so hidden from assistive
 * technology: the Summary sheet has the same services and counts as text.
 */
export default function ResourceMap(): ReactNode {
  const art = useBaseUrl('/img/art/hero.webp');
  return (
    <div className={styles.map} aria-hidden="true">
      <div className={styles.mapGrid}>
        {SERVICES.map((s) => (
          <React.Fragment key={s.name}>
            <span className={styles.mapLabel} style={place(s.at, 0, -1)}>
              {s.name} <b>{total(s)}</b>
            </span>
            {s.lines.flatMap((n, y) =>
              Array.from({length: n}, (_, x) => (
                <i
                  key={`${y}:${x}`}
                  className={UNTAGGED.has(`${s.name}:${y}:${x}`) ? styles.mapFound : styles.mapCell}
                  style={place(s.at, x, y)}
                />
              )),
            )}
            {s.name === 'S3' && (
              <span className={styles.mapTag} style={place(s.at, 0, 3)}>
                Owner: &quot;&quot;
              </span>
            )}
          </React.Fragment>
        ))}
      </div>
      {/* a background, not an <img>: only the dark theme downloads it */}
      <div className={styles.mapArt} style={{'--art': `url("${art}")`} as CSSProperties} />
      <span className={styles.mapScan} />
    </div>
  );
}
