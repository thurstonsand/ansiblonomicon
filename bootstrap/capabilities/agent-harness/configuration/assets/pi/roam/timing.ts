export function timingWarning(seconds: number): string | undefined {
  if (seconds <= 60) return;
  const severity =
    seconds > 300
      ? "Very slow feedback loop: over 5 minutes. Change the iteration strategy before repeating this command."
      : "Slow feedback loop: over 60 seconds.";
  return `[command-timing] Shell execution took ${seconds.toFixed(1)}s. ${severity} Find a narrower test, file, or reproduction for the next edit. Keep required full-suite validation for the final check; don't skip verification.`;
}
