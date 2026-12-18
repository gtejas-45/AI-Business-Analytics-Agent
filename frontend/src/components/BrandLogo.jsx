import logoSvg from "../assets/insightforge-logo.svg";

/**
 * Reusable InsightForge AI brand mark & optional wordmark.
 */
function BrandLogo({
  size = 40,
  showText = true,
  subtitle = "Autonomous Business Intelligence",
  titleClassName = "text-lg font-bold tracking-tight text-slate-900 dark:text-white",
  subtitleClassName = "text-[11px] text-slate-500 dark:text-slate-400",
}) {
  return (
    <div className="flex items-center gap-3">
      <img
        src={logoSvg}
        alt="InsightForge AI Logo"
        style={{ width: size, height: size }}
        className="shrink-0 rounded-xl shadow-sm"
      />
      {showText && (
        <div className="leading-tight">
          <span className={titleClassName}>
            InsightForge <span className="text-indigo-500 dark:text-indigo-400">AI</span>
          </span>
          {subtitle && <p className={subtitleClassName}>{subtitle}</p>}
        </div>
      )}
    </div>
  );
}

export default BrandLogo;
