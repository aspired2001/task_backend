# management/commands/debug_organizations.py
from django.core.management.base import BaseCommand
from django.db import connection
from core.models import Organization, Project, Task  # Replace 'your_app' with your actual app name
from django.utils import timezone


class Command(BaseCommand):
    help = 'Debug and fix organization data issues'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-test-org',
            action='store_true',
            help='Create test organizations if they don\'t exist',
        )
        parser.add_argument(
            '--fix-slugs',
            action='store_true',
            help='Fix organization slugs and ensure consistency',
        )
        parser.add_argument(
            '--show-raw',
            action='store_true',
            help='Show raw database queries for debugging',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=== Organization Debug & Fix Tool ===\n'))
        
        # 1. Check database connection and table structure
        self.check_database_structure()
        
        # 2. Analyze existing organizations
        self.analyze_organizations()
        
        # 3. Check for specific organization issues
        self.check_organization_issues()
        
        # 4. Create test organizations if requested
        if options['create_test_org']:
            self.create_test_organizations()
        
        # 5. Fix slug issues if requested
        if options['fix_slugs']:
            self.fix_organization_slugs()
        
        # 6. Show raw database data if requested
        if options['show_raw']:
            self.show_raw_data()
        
        # 7. Test GraphQL queries
        self.test_graphql_queries()
        
        self.stdout.write(self.style.SUCCESS('\n=== Debug Complete ==='))

    def check_database_structure(self):
        self.stdout.write(self.style.WARNING('1. Checking Database Structure...'))
        
        # Check if tables exist
        with connection.cursor() as cursor:
            # Get table names (adjust for your database)
            cursor.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = DATABASE() 
                AND table_name LIKE '%organization%'
            """)  # MySQL syntax - adjust for PostgreSQL if needed
            
            tables = cursor.fetchall()
            self.stdout.write(f"Organization-related tables: {[t[0] for t in tables]}")

    def analyze_organizations(self):
        self.stdout.write(self.style.WARNING('2. Analyzing Organizations...'))
        
        orgs = Organization.objects.all()
        active_orgs = Organization.objects.filter(is_active=True)
        
        self.stdout.write(f"Total organizations: {orgs.count()}")
        self.stdout.write(f"Active organizations: {active_orgs.count()}")
        
        if orgs.exists():
            self.stdout.write("\nAll organizations:")
            for org in orgs:
                projects_count = Project.objects.filter(organization=org).count()
                self.stdout.write(
                    f"  - ID: {org.id} | Slug: '{org.slug}' | Name: '{org.name}' | "
                    f"Active: {org.is_active} | Projects: {projects_count} | "
                    f"Created: {org.created_at.strftime('%Y-%m-%d %H:%M')}"
                )
        else:
            self.stdout.write(self.style.ERROR("No organizations found in database!"))

    def check_organization_issues(self):
        self.stdout.write(self.style.WARNING('3. Checking for Common Issues...'))
        
        # Check for duplicate slugs
        from django.db.models import Count
        duplicates = Organization.objects.values('slug').annotate(
            count=Count('id')
        ).filter(count__gt=1)
        
        if duplicates:
            self.stdout.write(self.style.ERROR("Duplicate slugs found:"))
            for dup in duplicates:
                self.stdout.write(f"  - Slug '{dup['slug']}' appears {dup['count']} times")
        
        # Check for empty slugs
        empty_slugs = Organization.objects.filter(slug='')
        if empty_slugs.exists():
            self.stdout.write(self.style.ERROR(f"Organizations with empty slugs: {empty_slugs.count()}"))
        
        # Check for inactive organizations
        inactive_orgs = Organization.objects.filter(is_active=False)
        if inactive_orgs.exists():
            self.stdout.write(self.style.WARNING(f"Inactive organizations: {inactive_orgs.count()}"))
            for org in inactive_orgs:
                self.stdout.write(f"  - {org.name} (slug: '{org.slug}')")

    def create_test_organizations(self):
        self.stdout.write(self.style.WARNING('4. Creating Test Organizations...'))
        
        test_orgs = [
            {
                'name': 'Acme Corporation',
                'slug': 'acme-corporation',
                'contact_email': 'contact@acme-corp.com'
            },
            {
                'name': 'Tech Startup',
                'slug': 'tech-startup',
                'contact_email': 'hello@techstartup.com'
            },
            {
                'name': 'Global Industries',
                'slug': 'global-industries',
                'contact_email': 'info@globalind.com'
            }
        ]
        
        for org_data in test_orgs:
            org, created = Organization.objects.get_or_create(
                slug=org_data['slug'],
                defaults={
                    'name': org_data['name'],
                    'contact_email': org_data['contact_email'],
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Created organization: {org.name} (slug: '{org.slug}')")
                )
                
                # Create a test project for each organization
                project = Project.objects.create(
                    organization=org,
                    name=f"Sample Project for {org.name}",
                    description="This is a test project created during debugging",
                    status='ACTIVE',
                    due_date=timezone.now().date()
                )
                self.stdout.write(f"  ↳ Created test project: {project.name}")
                
            else:
                self.stdout.write(f"• Organization already exists: {org.name}")

    def fix_organization_slugs(self):
        self.stdout.write(self.style.WARNING('5. Fixing Organization Slugs...'))
        
        from django.utils.text import slugify
        
        fixed_count = 0
        for org in Organization.objects.all():
            expected_slug = slugify(org.name)
            
            if org.slug != expected_slug:
                old_slug = org.slug
                org.slug = expected_slug
                org.save()
                fixed_count += 1
                self.stdout.write(
                    f"Fixed slug: '{old_slug}' → '{expected_slug}' for {org.name}"
                )
        
        if fixed_count == 0:
            self.stdout.write("No slug issues found.")
        else:
            self.stdout.write(self.style.SUCCESS(f"Fixed {fixed_count} organization slugs."))

    def show_raw_data(self):
        self.stdout.write(self.style.WARNING('6. Raw Database Data...'))
        
        with connection.cursor() as cursor:
            # Adjust table name for your setup
            table_name = f"{Organization._meta.app_label}_{Organization._meta.model_name}"
            cursor.execute(f"SELECT id, name, slug, is_active FROM {table_name}")
            
            rows = cursor.fetchall()
            self.stdout.write("Raw organization data:")
            for row in rows:
                self.stdout.write(f"  {row}")

    def test_graphql_queries(self):
        self.stdout.write(self.style.WARNING('7. Testing GraphQL Query Logic...'))
        
        # Test the same logic as your GraphQL resolvers
        test_slugs = ['acme-corporation', 'tech-startup', 'nonexistent-org']
        
        for slug in test_slugs:
            self.stdout.write(f"\nTesting slug: '{slug}'")
            
            try:
                org = Organization.objects.get(slug=slug, is_active=True)
                projects = Project.objects.filter(organization=org)
                
                self.stdout.write(
                    f"  ✓ Found: {org.name} with {projects.count()} projects"
                )
                
                # Show first few projects
                for project in projects[:3]:
                    self.stdout.write(f"    - {project.name} ({project.status})")
                    
            except Organization.DoesNotExist:
                self.stdout.write(f"  ✗ Not found")
                
                # Show similar slugs
                similar = Organization.objects.filter(slug__icontains=slug[:5])
                if similar.exists():
                    self.stdout.write("    Similar slugs:")
                    for org in similar:
                        self.stdout.write(f"      - '{org.slug}' ({org.name})")
            except Exception as e:
                self.stdout.write(f"  ✗ Error: {e}")

        # Test organization listing
        self.stdout.write(f"\nActive organizations available for frontend:")
        for org in Organization.objects.filter(is_active=True):
            self.stdout.write(f"  - {org.slug} ({org.name})")