export default function ThemeToggle() {
  return <select className="theme-choice" aria-label="Color theme" title="Color theme" data-appearance-choice
    defaultValue={document.documentElement.dataset.appearance ?? "system"}>
    <option value="system">System</option>
    <option value="light">Light</option>
    <option value="dark">Dark</option>
  </select>;
}
