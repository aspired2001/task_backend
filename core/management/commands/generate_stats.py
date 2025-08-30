from django.core.management.base import BaseCommand
from core.models import Organization, Project, Task


class Command(BaseCommand):
    help = 'Generate statistics for all organizations'

    def add_arguments(self, parser):
        parser.add_argument(
            '--organization',
            type=str,
            help='Generate stats for specific organization slug',
        )
        parser.add_argument(
            '--export',
            type=str,
            help='Export stats to CSV file',
        )

    def handle(self, *args, **options):
        if options['organization']:
            orgs = Organization.objects.filter(slug=options['organization'])
        else:
            orgs = Organization.objects.all()

        stats_data = []
        
        for org in orgs:
            projects = Project.objects.for_organization(org)
            tasks = Task.objects.for_organization(org)
            
            stats = {
                'organization': org.name,
                'slug': org.slug,
                'total_projects': projects.count(),
                'active_projects': projects.filter(status='ACTIVE').count(),
                'completed_projects': projects.filter(status='COMPLETED').count(),
                'total_tasks': tasks.count(),
                'completed_tasks': tasks.filter(status='DONE').count(),
                'overdue_tasks': tasks.filter(
                    due_date__lt=timezone.now(),
                    status__in=['TODO', 'IN_PROGRESS']
                ).count(),
            }
            
            if stats['total_tasks'] > 0:
                stats['completion_rate'] = round(
                    (stats['completed_tasks'] / stats['total_tasks']) * 100, 2
                )
            else:
                stats['completion_rate'] = 0
            
            stats_data.append(stats)
            
            self.stdout.write(f"\n{org.name} ({org.slug}):")
            self.stdout.write(f"  Projects: {stats['total_projects']} total, {stats['active_projects']} active")
            self.stdout.write(f"  Tasks: {stats['total_tasks']} total, {stats['completed_tasks']} completed")
            self.stdout.write(f"  Completion Rate: {stats['completion_rate']}%")
            self.stdout.write(f"  Overdue Tasks: {stats['overdue_tasks']}")

        if options['export']:
            import csv
            with open(options['export'], 'w', newline='') as csvfile:
                fieldnames = stats_data[0].keys() if stats_data else []
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(stats_data)
            
            self.stdout.write(
                self.style.SUCCESS(f'Stats exported to {options["export"]}')
            )