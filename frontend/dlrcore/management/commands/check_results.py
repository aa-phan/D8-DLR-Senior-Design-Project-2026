"""The phase gate for success criterion 3 (UI-03, UI-17, UI-19, D-13).

    DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key \\
        manage.py check_results [--report]

The command reads the results document, the recording sheet, the domain review and the phase files,
lists everything still open, and exits non-zero until the people have done their part. It reads no
database; the offline prefix above only lets the settings start without the real key.

Exit status: 0 nothing is open and every bar is met, 1 anything is open or invalid, 3 everything is
recorded but a bar is missed (a recorded failure is never reported as a pass).
"""

from django.core.management.base import BaseCommand, CommandError

from dlrcore.tests.usability_results import (
    default_paths,
    evaluate,
    report_markdown,
    summary_lines,
)

OPEN = 1
MISSED = 3


class Command(BaseCommand):
    help = (
        "Check the evidence for criterion 3 (UI-03 five-second test, UI-17 usability bars, UI-19 "
        "domain review, D-13 human checkpoint). Exit 0 when nothing is open and every bar is met, "
        "1 while anything is open or invalid, 3 when everything is recorded but a bar is missed. "
        "Reads no database; run it with the offline prefix: DJANGO_DEBUG=1 "
        "SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key"
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--report",
            action="store_true",
            help="print only the result tables as Markdown (the exit status is unchanged)",
        )

    def handle(self, *args, **options):
        evaluation = evaluate(default_paths())
        out = self.stdout.write
        if options["report"]:
            out(report_markdown(evaluation))
        else:
            out("Pre-registered bars:")
            for key, (value, _words) in evaluation.bars.items():
                out(f"  {key}: {value}" if value else f"  {key}")
            changed = evaluation.bars_committed_at
            out(f"Bars last changed: {changed.isoformat() if changed else 'unknown'}")
            for line in summary_lines(evaluation):
                out(line)
            for tag, text in evaluation.items:
                out(f"[{tag}] {text}")
        code = evaluation.exit_code
        if code == OPEN:
            raise CommandError(
                f"criterion 3 is open: {len(evaluation.open_items)} item(s) to resolve", returncode=OPEN
            )
        if code == MISSED:
            missed = [name for name, verdict in evaluation.verdicts.items() if verdict == "fail"]
            raise CommandError(
                f"everything is recorded but a bar is missed: {', '.join(missed)}", returncode=MISSED
            )
