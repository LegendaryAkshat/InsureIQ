export default function Wave() {
  const shield =
    "M0 -91 C29 -72 58 -70 82 -66 V-6 C82 49 47 81 0 102 C-47 81 -82 49 -82 -6 V-66 C-58 -70 -29 -72 0 -91Z";
  return (
    <svg
      className="wave"
      aria-hidden="true"
      viewBox="0 0 560 270"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <linearGradient id="glass" x1="0" y1="0" x2=".94" y2=".96">
          <stop stopColor="#bdfff3" />
          <stop offset=".32" stopColor="#45d7c3" />
          <stop offset=".73" stopColor="#0a9b95" />
          <stop offset="1" stopColor="#086b81" />
        </linearGradient>
        <linearGradient id="edge" x2="1" y2=".3">
          <stop stopColor="#f0fffd" />
          <stop offset="1" stopColor="#69ebd6" />
        </linearGradient>
        <pattern id="dots" width="15" height="15" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r="1" fill="#218f9a" opacity=".24" />
        </pattern>
        <filter id="blur" x="-60%" y="-200%" width="220%" height="500%">
          <feGaussianBlur stdDeviation="9" />
        </filter>
      </defs>
      <rect width="560" height="270" fill="url(#dots)" />
      <g transform="translate(322 131)">
        {[126, 154, 188, 228].map((r) => (
          <circle
            key={r}
            r={r}
            fill="none"
            stroke="#299d9c"
            strokeOpacity=".22"
          />
        ))}
        <ellipse
          cy="108"
          rx="75"
          ry="7"
          fill="#007473"
          opacity=".27"
          filter="url(#blur)"
        />
        <g transform="rotate(9) skewY(-5)">
          <path
            d={shield}
            transform="translate(14 4)"
            fill="#007c86"
            opacity=".75"
          />
          <path
            d={shield}
            transform="translate(7 2)"
            fill="#18c6b5"
            stroke="#7ffde0"
            strokeWidth="2"
          />
          <path
            d={shield}
            fill="url(#glass)"
            stroke="url(#edge)"
            strokeWidth="4"
          />
          <path
            d={shield}
            transform="scale(.86)"
            fill="none"
            stroke="#fff"
            strokeWidth="1.4"
            opacity=".6"
          />
          <path
            d="M0 -86 Q38 -65 79 -64 L79 -38 Q25 -12 -75 20 Q-80 -4 -79 -64 Q-35 -66 0 -86Z"
            fill="white"
            opacity=".15"
          />
          <path
            d="M-46 0H-25L-11 -32L7 30L23 -6H45"
            stroke="white"
            strokeWidth="10"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </g>
        {[
          [-141, -50],
          [123, 51],
          [-106, 73],
          [145, -92],
        ].map(([x, y], i) => (
          <g key={i} transform={`translate(${x} ${y})`}>
            <circle r={i % 2 ? 16 : 11} fill="#f1fffc" opacity=".87" />
            <path
              d="M-5 0H5M0 -5V5"
              stroke="#0c9b8b"
              strokeWidth="3"
              strokeLinecap="round"
            />
          </g>
        ))}
      </g>
    </svg>
  );
}
