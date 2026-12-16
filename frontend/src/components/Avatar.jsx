import { initials } from "../utils/format.js";

const palette = [
  "bg-brand-100 text-brand-700",
  "bg-emerald-100 text-emerald-700",
  "bg-amber-100 text-amber-700",
  "bg-rose-100 text-rose-700",
  "bg-violet-100 text-violet-700",
  "bg-sky-100 text-sky-700",
];

export default function Avatar({ name = "", size = "md", className = "" }) {
  const sizes = {
    sm: "h-8 w-8 text-xs",
    md: "h-10 w-10 text-sm",
    lg: "h-14 w-14 text-lg",
    xl: "h-20 w-20 text-2xl",
  };
  const index = name.split("").reduce((total, char) => total + char.charCodeAt(0), 0) % palette.length;
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-full font-bold ${palette[index]} ${sizes[size]} ${className}`}
      title={name}
    >
      {initials(name)}
    </span>
  );
}
