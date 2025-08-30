from django.core.management.base import BaseCommand
from tests.fixtures import create_sample_data


class Command(BaseCommand):
    help = 'Create sample data for development and testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before creating sample data',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            from core.models import Organization
            Organization.objects.all().delete()
            self.stdout.write(
                self.style.SUCCESS('Existing data cleared.')
            )

        self.stdout.write('Creating sample data...')
        data = create_sample_data()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created:\n'
                f'- {len(data["organizations"])} organizations\n'
                f'- {len(data["projects"])} projects\n'
                f'- {len(data["tasks"])} tasks\n'
                f'- {len(data["comments"])} comments'
            )
        )