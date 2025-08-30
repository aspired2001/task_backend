"""
Test fixtures for the project management system.
Provides sample data for testing and development.
"""

from django.utils import timezone
from core.models import Organization, Project, Task, TaskComment


def create_sample_data():
    """Create comprehensive sample data for testing."""
    
    # Create organizations
    org1 = Organization.objects.create(
        name="Tech Startup Inc",
        slug="acme-corporation",
        contact_email="admin@techstartup.com"
    )
    
    org2 = Organization.objects.create(
        name="Design Agency Co",
        slug="design-agency", 
        contact_email="hello@designagency.com"
    )
    
    # Create projects for org1
    project1 = Project.objects.create(
        organization=org1,
        name="Mobile App Development",
        description="Build a revolutionary mobile application",
        status="ACTIVE",
        due_date=timezone.now().date() + timezone.timedelta(days=90)
    )
    
    project2 = Project.objects.create(
        organization=org1,
        name="Website Redesign",
        description="Complete overhaul of company website",
        status="COMPLETED",
        due_date=timezone.now().date() - timezone.timedelta(days=30)
    )
    
    project3 = Project.objects.create(
        organization=org1,
        name="API Integration",
        description="Integrate third-party APIs",
        status="ON_HOLD",
        due_date=timezone.now().date() + timezone.timedelta(days=60)
    )
    
    # Create projects for org2
    project4 = Project.objects.create(
        organization=org2,
        name="Brand Identity Design",
        description="Create comprehensive brand identity",
        status="ACTIVE",
        due_date=timezone.now().date() + timezone.timedelta(days=45)
    )
    
    # Create tasks for project1 (Mobile App)
    task1 = Task.objects.create(
        project=project1,
        title="User Research & Analysis",
        description="Conduct user interviews and market analysis",
        status="DONE",
        priority="HIGH",
        assignee_email="researcher@techstartup.com",
        due_date=timezone.now() - timezone.timedelta(days=10)
    )
    
    task2 = Task.objects.create(
        project=project1,
        title="UI/UX Design",
        description="Design user interface and experience",
        status="IN_PROGRESS",
        priority="HIGH",
        assignee_email="designer@techstartup.com",
        due_date=timezone.now() + timezone.timedelta(days=15)
    )
    
    task3 = Task.objects.create(
        project=project1,
        title="Backend API Development",
        description="Develop RESTful API endpoints",
        status="TODO",
        priority="MEDIUM",
        assignee_email="backend@techstartup.com",
        due_date=timezone.now() + timezone.timedelta(days=30)
    )
    
    task4 = Task.objects.create(
        project=project1,
        title="Frontend Development",
        description="Build React Native mobile app",
        status="TODO",
        priority="MEDIUM",
        assignee_email="frontend@techstartup.com",
        due_date=timezone.now() + timezone.timedelta(days=45)
    )
    
    task5 = Task.objects.create(
        project=project1,
        title="Testing & QA",
        description="Comprehensive testing and quality assurance",
        status="TODO",
        priority="LOW",
        assignee_email="qa@techstartup.com",
        due_date=timezone.now() + timezone.timedelta(days=60)
    )
    
    # Create overdue task
    task6 = Task.objects.create(
        project=project1,
        title="Security Audit",
        description="Perform security vulnerability assessment",
        status="TODO",
        priority="URGENT",
        assignee_email="security@techstartup.com",
        due_date=timezone.now() - timezone.timedelta(days=5)
    )
    
    # Create tasks for project2 (Website Redesign - Completed)
    task7 = Task.objects.create(
        project=project2,
        title="Content Strategy",
        description="Plan website content and structure",
        status="DONE",
        priority="MEDIUM",
        assignee_email="content@techstartup.com"
    )
    
    task8 = Task.objects.create(
        project=project2,
        title="Visual Design",
        description="Create website mockups and designs",
        status="DONE",
        priority="HIGH",
        assignee_email="designer@techstartup.com"
    )
    
    task9 = Task.objects.create(
        project=project2,
        title="Frontend Implementation",
        description="Code the website frontend",
        status="DONE",
        priority="MEDIUM",
        assignee_email="frontend@techstartup.com"
    )
    
    # Create tasks for project4 (Brand Identity - Design Agency)
    task10 = Task.objects.create(
        project=project4,
        title="Brand Discovery Workshop",
        description="Workshop with client to understand brand values",
        status="DONE",
        priority="HIGH",
        assignee_email="strategist@designagency.com"
    )
    
    task11 = Task.objects.create(
        project=project4,
        title="Logo Design Concepts",
        description="Create initial logo design concepts",
        status="IN_PROGRESS",
        priority="HIGH",
        assignee_email="designer@designagency.com",
        due_date=timezone.now() + timezone.timedelta(days=7)
    )
    
    task12 = Task.objects.create(
        project=project4,
        title="Brand Guidelines Document",
        description="Develop comprehensive brand guidelines",
        status="TODO",
        priority="MEDIUM",
        assignee_email="designer@designagency.com",
        due_date=timezone.now() + timezone.timedelta(days=20)
    )
    
    # Create comments
    TaskComment.objects.create(
        task=task1,
        content="Research phase completed successfully. Key insights documented.",
        author_email="researcher@techstartup.com"
    )
    
    TaskComment.objects.create(
        task=task1,
        content="Great work on the user personas. This will guide our design decisions.",
        author_email="manager@techstartup.com"
    )
    
    TaskComment.objects.create(
        task=task2,
        content="First round of wireframes ready for review. Scheduling design review meeting.",
        author_email="designer@techstartup.com"
    )
    
    TaskComment.objects.create(
        task=task2,
        content="Please incorporate accessibility guidelines in the design phase.",
        author_email="qa@techstartup.com"
    )
    
    TaskComment.objects.create(
        task=task6,
        content="This is overdue and critical for launch. Need immediate attention.",
        author_email="manager@techstartup.com"
    )
    
    TaskComment.objects.create(
        task=task11,
        content="Client loved the initial concepts. Moving forward with Option B.",
        author_email="account@designagency.com"
    )
    
    TaskComment.objects.create(
        task=task11,
        content="Will incorporate client feedback and prepare refined versions.",
        author_email="designer@designagency.com"
    )
    
    return {
        'organizations': [org1, org2],
        'projects': [project1, project2, project3, project4],
        'tasks': [task1, task2, task3, task4, task5, task6, task7, task8, task9, task10, task11, task12],
        'comments': TaskComment.objects.all()
    }