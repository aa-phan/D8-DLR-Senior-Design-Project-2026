"""The phase gate for success criterion 3 (UI-03, UI-17, UI-19, D-13).

    DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key \\
        manage.py check_results [--report]

The command reads the results document, the recording sheet, the domain review and the phase files,
lists everything still open, and exits non-zero until the people have done their part. It reads no
database; the offline prefix above only lets the settings start without the real key.
"""

from django.core.management.base import BaseCommand, CommandError

from dlrcore.tests.usability_results import OPEN_TAGS, default_paths, evaluate


class Command(BaseCommand):
    help = (
        "Check the evidence for criterion 3 (UI-03 five-second test, UI-17 usability bars, UI-19 "
        "domain review, D-13 human checkpoint). Exit 1 while anything is open or invalid. Reads no "
        "database; run it with the offline prefix: DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid "
        "SUPABASE_PUBLISHABLE_KEY=offline-not-a-key"
    )

    def handle(self, *args, **options):
        evaluation = evaluate(default_paths())
        out = self.stdout.write
        out("Pre-registered bars:")
        for key, (value, words) in evaluation.bars.items():
            out(f"  {key}: {value}" if value else f"  {key}")
        changed = evaluation.bars_committed_at
        out(f"Bars last changed: {changed.isoformat() if changed else 'unknown'}")
        open_items = [item for item in evaluation.items if item[0] in OPEN_TAGS]
        for tag, text in evaluation.items:
            out(f"[{tag}] {text}")
        if open_items:
            raise CommandError(f"criterion 3 is open: {len(open_items)} item(s) to resolve", returncode=1)
