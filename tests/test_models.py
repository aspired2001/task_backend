from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError
from core.models import Organization, Project, Task, TaskComment


class OrganizationModelTest(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(
            name="Test Organization",
            contact_email="test@example.com"
        )

    def test_organization_creation(self):
        self.assertEqual(self.org.name, "Test Organization")
        self.assertEqual(self.org.slug, "test-organization")
        self.assertEqual(self.org.contact_email, "test@example.com")
        self.assertTrue(self.org.is_active)

    def test_organization_str_method(self):
        self.assertEqual(str(self.org), "Test Organization")

    def test_get_by_slug(self):
        org = Organization.objects.get_by_slug("test-organization")
        self.assertEqual(org, self.org)

    def test_get_by_slug_not_found(self):
        with self.assertRaises(ValidationError):
            Organization.objects.get_by_slug("non-existent")


class ProjectModelTest(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(
            name="Test Organization",
            contact_email="test@example.com"
        )
        self.project = Project.objects.create(
            organization=self.org,
            name="Test Project",
            description="Test Description",
            status="ACTIVE"
        )

    def test_project_creation(self):
        self.assertEqual(self.project.name, "Test Project")
        self.assertEqual(self.project.organization, self.org)
        self.assertEqual(self.project.status, "ACTIVE")

    def test_project_str_method(self):
        expected = f"{self.org.name} - {self.project.name}"
        self.assertEqual(str(self.project), expected)

    def test_project_for_organization_manager(self):
        projects = Project.objects.for_organization(self.org)
        self.assertIn(self.project, projects)

    def test_completion_rate_no_tasks(self):
        self.assertEqual(self.project.get_completion_rate(), 0)

    def test_completion_rate_with_tasks(self):
        # Create tasks
        Task.objects.create(
            project=self.project,
            title="Task 1",
            status="DONE"
        )
        Task.objects.create(
            project=self.project,
            title="Task 2",
            status="TODO"
        )
        
        self.assertEqual(self.project.get_completion_rate(), 50.0)


class TaskModelTest(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(
            name="Test Organization",
            contact_email="test@example.com"
        )
        self.project = Project.objects.create(
            organization=self.org,
            name="Test Project"
        )
        self.task = Task.objects.create(
            project=self.project,
            title="Test Task",
            description="Test Description",
            assignee_email="assignee@example.com"
        )

    def test_task_creation(self):
        self.assertEqual(self.task.title, "Test Task")
        self.assertEqual(self.task.project, self.project)
        self.assertEqual(self.task.status, "TODO")
        self.assertEqual(self.task.priority, "MEDIUM")

    def test_task_str_method(self):
        expected = f"{self.project.name} - {self.task.title}"
        self.assertEqual(str(self.task), expected)

    def test_is_overdue_no_due_date(self):
        self.assertFalse(self.task.is_overdue)

    def test_is_overdue_future_date(self):
        future_date = timezone.now() + timezone.timedelta(days=1)
        self.task.due_date = future_date
        self.task.save()
        self.assertFalse(self.task.is_overdue)

    def test_is_overdue_past_date(self):
        past_date = timezone.now() - timezone.timedelta(days=1)
        self.task.due_date = past_date
        self.task.save()
        self.assertTrue(self.task.is_overdue)

    def test_is_overdue_completed_task(self):
        past_date = timezone.now() - timezone.timedelta(days=1)
        self.task.due_date = past_date
        self.task.status = "DONE"
        self.task.save()
        self.assertFalse(self.task.is_overdue)


class TaskCommentModelTest(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(
            name="Test Organization",
            contact_email="test@example.com"
        )
        self.project = Project.objects.create(
            organization=self.org,
            name="Test Project"
        )
        self.task = Task.objects.create(
            project=self.project,
            title="Test Task"
        )
        self.comment = TaskComment.objects.create(
            task=self.task,
            content="Test comment",
            author_email="author@example.com"
        )

    def test_comment_creation(self):
        self.assertEqual(self.comment.content, "Test comment")
        self.assertEqual(self.comment.task, self.task)
        self.assertEqual(self.comment.author_email, "author@example.com")

    def test_comment_str_method(self):
        expected = f"Comment on {self.task.title} by {self.comment.author_email}"
        self.assertEqual(str(self.comment), expected)

    def test_comments_count_on_task(self):
        self.assertEqual(self.task.get_comments_count(), 1)
        
        # Add another comment
        TaskComment.objects.create(
            task=self.task,
            content="Another comment",
            author_email="another@example.com"
        )
        
        self.assertEqual(self.task.get_comments_count(), 2)