"""
Fill in reports/FINDINGS.md from templates/FINDINGS.md.jinja.

Every {{metrics.x.y}} in the template is replaced with the value from
reports/metrics.json, so the report never has numbers typed in by hand.
"""

import os
import re
import json


def get_nested(data, path):
    keys = path.split(".")
    val = data
    for k in keys:
        if isinstance(val, dict) and k in val:
            val = val[k]
        elif isinstance(val, list) and k.isdigit():
            val = val[int(k)]
        else:
            return f"MISSING:{path}"
    return val


def render_file(template_path, output_path, metrics):
    with open(template_path, "r", encoding="utf-8") as f:
        content = f.read()

    def replacer(match):
        path = match.group(1).strip()
        val = get_nested(metrics, path)
        if isinstance(val, bool):
            return str(val)
        elif isinstance(val, float):
            return f"{val:,.2f}" if abs(val) >= 100 else f"{val}"
        elif isinstance(val, int):
            return f"{val:,}"
        return str(val)

    # Keys can contain spaces and "&" (department names), so match anything up to "}}".
    rendered = re.sub(r"\{\{metrics\.([^{}]+?)\}\}", replacer, content)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(rendered)
    if "MISSING:" in rendered:
        raise SystemExit(f"Some values are missing from metrics.json, see {output_path}")
    print(f"Wrote {output_path}")


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(base_dir, ".."))
    metrics_path = os.path.join(project_root, "reports", "metrics.json")

    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    # Render reports/FINDINGS.md (README.md is maintained directly and must not be overwritten)
    findings_template = os.path.join(project_root, "templates", "FINDINGS.md.jinja")
    findings_out = os.path.join(project_root, "reports", "FINDINGS.md")
    if os.path.exists(findings_template):
        render_file(findings_template, findings_out, metrics)


if __name__ == "__main__":
    main()
