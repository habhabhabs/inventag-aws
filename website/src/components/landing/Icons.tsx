/**
 * Line icons for the landing page, drawn for this site on a 24px grid with a
 * 1.5px stroke, square-ish joins and no fills, to match the logo's
 * geometry. Decorative: always aria-hidden, the text next to them carries
 * the meaning.
 */
import React, {type ReactNode, type SVGProps} from 'react';

function Svg({children, ...props}: SVGProps<SVGSVGElement> & {children: ReactNode}): ReactNode {
  return (
    <svg
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="square"
      strokeLinejoin="miter"
      aria-hidden="true"
      focusable="false"
      {...props}>
      {children}
    </svg>
  );
}

export const IconCopy = () => (
  <Svg width="16" height="16">
    <rect x="8.75" y="8.75" width="11.5" height="11.5" />
    <path d="M15.25 8.75v-5H3.75v11.5h5" />
  </Svg>
);

export const IconDone = () => (
  <Svg width="16" height="16">
    <path d="m4.5 12.5 4.5 4.5 10.5-10.5" />
  </Svg>
);
