import { useEffect, useState } from "react";


function formatRemaining(targetDate: string) {
  const diff = new Date(targetDate).getTime() - Date.now();
  if (diff <= 0) {
    return "Scaduto";
  }

  const totalMinutes = Math.floor(diff / 60000);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;

  if (hours > 0) {
    return `${hours}h ${minutes.toString().padStart(2, "0")}m`;
  }

  return `${minutes}m`;
}

interface CountdownTimerProps {
  targetDate: string;
  label: string;
}

export function CountdownTimer({ targetDate, label }: CountdownTimerProps) {
  const [value, setValue] = useState(() => formatRemaining(targetDate));

  useEffect(() => {
    setValue(formatRemaining(targetDate));
    const intervalId = window.setInterval(() => {
      setValue(formatRemaining(targetDate));
    }, 1000);

    return () => {
      window.clearInterval(intervalId);
    };
  }, [targetDate]);

  return (
    <p className="text-sm font-medium text-ink/70">
      {label}: <span className="font-semibold text-ink">{value}</span>
    </p>
  );
}
