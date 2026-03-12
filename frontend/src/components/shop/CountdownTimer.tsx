import { useEffect, useState } from "react";


function formatCountdown(targetDate: string) {
  const diff = new Date(targetDate).getTime() - Date.now();
  if (diff <= 0) {
    return "00:00";
  }

  const totalSeconds = Math.floor(diff / 1000);
  const totalMinutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;

  return `${totalMinutes.toString().padStart(2, "0")}:${seconds.toString().padStart(2, "0")}`;
}

interface CountdownTimerProps {
  targetDate: string;
}

export function CountdownTimer({ targetDate }: CountdownTimerProps) {
  const [value, setValue] = useState(() => formatCountdown(targetDate));

  useEffect(() => {
    setValue(formatCountdown(targetDate));
    const intervalId = window.setInterval(() => {
      setValue(formatCountdown(targetDate));
    }, 1000);

    return () => {
      window.clearInterval(intervalId);
    };
  }, [targetDate]);

  return (
    <div className="inline-flex rounded-2xl bg-amber-100 px-3 py-2 text-sm font-semibold text-amber-800">
      {value}
    </div>
  );
}
