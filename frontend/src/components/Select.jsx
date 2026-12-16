export default function Select({ value, onChange, options, placeholder, className = "" }) {
  return (
    <select
      className={`input cursor-pointer ${className}`}
      value={value}
      onChange={(event) => onChange(event.target.value)}
    >
      {placeholder && <option value="">{placeholder}</option>}
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </select>
  );
}
