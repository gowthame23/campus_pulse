import csv
import io
from typing import Any, Dict, List, Tuple

from utils.logger import get_logger

logger = get_logger(__name__)


class SetupTemplatesParserMixin:
    def get_template(
        self, import_type: str, format_type: str = "csv"
    ) -> Tuple[bytes, str, str]:
        import_type = (import_type or "").lower().strip()
        format_type = (format_type or "csv").lower().strip()

        templates = {
            "locations": {
                "headers": ["name", "parent", "type", "warden_email_or_phone"],
                "sample": [
                    "Block A - Floor 2",
                    "Hostel Block A",
                    "hostel",
                    "warden.blocka@campus.edu",
                ],
                "filename_base": "locations_import_template",
            },
            "staff": {
                "headers": ["name", "role", "email", "phone", "teams"],
                "sample": [
                    "Ramesh Kumar",
                    "Employee",
                    "",
                    "9876543210",
                    "Electrical Team, Plumbing Team",
                ],
                "filename_base": "staff_import_template",
            },
            "teams": {
                "headers": [
                    "team name",
                    "department",
                    "places",
                    "coordinator",
                    "backup",
                    "members",
                ],
                "sample": [
                    "Block A Electrical",
                    "Electrical",
                    "Hostel Block A, Block B",
                    "coord.elec@campus.edu",
                    "backup.elec@campus.edu",
                    "9876543210, 9876543211",
                ],
                "filename_base": "teams_import_template",
            },
            "emergency_contacts": {
                "headers": [
                    "department",
                    "location",
                    "name",
                    "phone",
                    "order",
                    "day_only",
                    "night_only",
                ],
                "sample": [
                    "Electrical",
                    "Hostel Block A",
                    "Duty Electrician",
                    "9876543210",
                    "1",
                    "no",
                    "yes",
                ],
                "filename_base": "emergency_contacts_import_template",
            },
        }

        tpl = templates.get(import_type)
        if not tpl:
            raise ValueError(
                f"Unknown import type: {import_type}. Supported: {list(templates.keys())}"
            )

        headers = tpl["headers"]
        sample = tpl["sample"]

        if format_type in ("xlsx", "excel"):
            try:
                import openpyxl

                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = f"{import_type.title()} Template"
                ws.append(headers)
                ws.append(sample)
                output = io.BytesIO()
                wb.save(output)
                output.seek(0)
                return (
                    output.getvalue(),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    f"{tpl['filename_base']}.xlsx",
                )
            except Exception as e:
                logger.warning(f"openpyxl failed, falling back to CSV: {e}")

        # Default CSV
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerow(sample)
        return (
            output.getvalue().encode("utf-8"),
            "text/csv",
            f"{tpl['filename_base']}.csv",
        )

    def _parse_file_rows(
        self, file_contents: bytes, filename: str
    ) -> List[Tuple[int, Dict[str, str]]]:
        filename_lower = (filename or "").lower()
        rows_data = []

        if filename_lower.endswith(".xlsx") or filename_lower.endswith(".xls"):
            try:
                import openpyxl

                wb = openpyxl.load_workbook(
                    filename=io.BytesIO(file_contents), data_only=True
                )
                sheet = wb.active
                headers = [str(cell.value or "").strip().lower() for cell in sheet[1]]
                for idx, row in enumerate(
                    sheet.iter_rows(min_row=2, values_only=True), start=2
                ):
                    row_dict = {}
                    has_content = False
                    for h, val in zip(headers, row):
                        if h:
                            str_val = str(val).strip() if val is not None else ""
                            row_dict[h] = str_val
                            if str_val:
                                has_content = True
                    if has_content:
                        rows_data.append((idx, row_dict))
                return rows_data
            except Exception as e:
                logger.warning(f"Excel parsing fallback to CSV: {e}")

        # Fallback / standard CSV parsing
        text = file_contents.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        for idx, row in enumerate(reader, start=2):
            norm_row = {
                str(k or "").strip().lower(): str(v or "").strip()
                for k, v in row.items()
            }
            if any(norm_row.values()):
                rows_data.append((idx, norm_row))
        return rows_data

    def preview_import(
        self, import_type: str, file_contents: bytes, filename: str
    ) -> Dict[str, Any]:
        rows_data = self._parse_file_rows(file_contents, filename)
        import_type = (import_type or "").lower().strip()

        if import_type == "locations":
            validated_rows = self._validate_location_rows(rows_data)
        elif import_type == "staff":
            validated_rows = self._validate_staff_rows(rows_data)
        elif import_type == "teams":
            validated_rows = self._validate_team_rows(rows_data)
        elif import_type == "emergency_contacts":
            validated_rows = self._validate_emergency_contact_rows(rows_data)
        else:
            raise ValueError(f"Unknown import type: {import_type}")

        valid_count = sum(1 for r in validated_rows if r["is_valid"])
        invalid_count = len(validated_rows) - valid_count

        return {
            "import_type": import_type,
            "total_rows": len(validated_rows),
            "valid_count": valid_count,
            "invalid_count": invalid_count,
            "rows": validated_rows,
        }

    def execute_import(
        self, import_type: str, file_contents: bytes, filename: str, creator
    ) -> Dict[str, Any]:
        preview = self.preview_import(import_type, file_contents, filename)
        valid_rows = [r for r in preview["rows"] if r["is_valid"]]
        invalid_rows = [r for r in preview["rows"] if not r["is_valid"]]

        if import_type == "locations":
            result = self._execute_location_import(valid_rows, invalid_rows, creator)
        elif import_type == "staff":
            result = self._execute_staff_import(valid_rows, invalid_rows, creator)
        elif import_type == "teams":
            result = self._execute_team_import(valid_rows, invalid_rows, creator)
        elif import_type == "emergency_contacts":
            result = self._execute_emergency_contacts_import(
                valid_rows, invalid_rows, creator
            )
        else:
            raise ValueError(f"Unknown import type: {import_type}")

        return result
