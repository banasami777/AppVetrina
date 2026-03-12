interface PickupCodeInputProps {
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
}

export function PickupCodeInput({
  value,
  onChange,
  disabled = false,
}: PickupCodeInputProps) {
  return (
    <input
      inputMode="numeric"
      pattern="[0-9]*"
      maxLength={6}
      value={value}
      disabled={disabled}
      onChange={(event) => onChange(event.target.value.replace(/\D/g, "").slice(0, 6))}
      placeholder="000000"
      className="w-full rounded-[24px] border border-ink/10 bg-white px-4 py-5 text-center text-3xl font-semibold tracking-[0.35em] text-ink outline-none focus:border-clay disabled:cursor-not-allowed disabled:opacity-60"
    />
  );
}
