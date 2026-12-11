export default function Wave() {
  function point(i: number, j: number) {
    const x = i * 7;
    const y =
      145 +
      j * 1.85 +
      Math.sin(i * 0.085 + j * 0.038) * 18 -
      (112 - j * 0.74) * Math.exp(-(((i - 63 - j * 0.48) / 17) ** 2)) -
      47 * Math.exp(-(((i - 34 + j * 0.3) / 11) ** 2));
    return [x, Math.round(y * 10) / 10];
  }
  return (
    <svg
      aria-hidden="true"
      className="wave"
      viewBox="0 0 700 260"
      preserveAspectRatio="none"
    >
      <defs>
        <linearGradient id="sea">
          <stop stopColor="#0f3450" stopOpacity="0" />
          <stop offset=".34" stopColor="#27dacc" />
          <stop offset=".66" stopColor="#69fce2" />
          <stop offset="1" stopColor="#829ffc" />
        </linearGradient>
        <pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r=".9" fill="#88e9fd" opacity=".27" />
        </pattern>
      </defs>
      <rect width="700" height="260" fill="url(#dots)" />
      {Array.from({ length: 54 }, (_, j) => (
        <polyline
          key={j}
          points={Array.from({ length: 101 }, (_, i) =>
            point(i, j).join(","),
          ).join(" ")}
          fill="none"
          stroke="url(#sea)"
          strokeWidth={j % 6 === 0 ? 1.45 : 0.8}
          opacity={0.92 - j / 90}
        />
      ))}
      {[
        [42, 14],
        [62, 1],
        [78, 14],
        [88, 28],
        [56, 32],
        [29, 35],
      ].map(([i, j]) => {
        const [x, y] = point(i, j);
        return (
          <g key={i}>
            <circle cx={x} cy={y} r="12" fill="#66ffdf" opacity=".14" />
            <circle
              cx={x}
              cy={y}
              r="4"
              fill="#bdfff5"
              stroke="#23e9c5"
              strokeWidth="2"
            />
          </g>
        );
      })}
    </svg>
  );
}
