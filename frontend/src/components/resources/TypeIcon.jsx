import Icon from "../common/Icon";

const TONES = 5;

/** Coloured icon tile for a resource type ({ id, icon }). Colours cycle by type id. */
export default function TypeIcon({ type, size = 18, className = "" }) {
  const tone = type ? (type.id - 1) % TONES : TONES - 1;
  return (
    <span className={`type-icon type-tone-${tone} ${className}`.trim()}>
      <Icon name={type?.icon || "shapes"} size={size} />
    </span>
  );
}
