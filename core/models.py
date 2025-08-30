from django.db import models
from django.utils.text import slugify
from django.core.exceptions import ValidationError
from django.utils import timezone


class OrganizationManager(models.Manager):
    def get_by_slug(self, slug):
        """Get organization by slug for multi-tenant operations"""
        try:
            return self.get(slug=slug)
        except self.model.DoesNotExist:
            raise ValidationError(f"Organization with slug '{slug}' does not exist")


class Organization(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, max_length=100)
    contact_email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ['name']
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_projects_count(self):
        return self.projects.count()

    def get_active_projects_count(self):
        return self.projects.filter(status='ACTIVE').count()


class ProjectManager(models.Manager):
    def for_organization(self, organization):
        """Get projects for a specific organization"""
        return self.filter(organization=organization)

    def active_projects(self, organization=None):
        """Get active projects, optionally filtered by organization"""
        qs = self.filter(status='ACTIVE')
        if organization:
            qs = qs.filter(organization=organization)
        return qs


class Project(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('ON_HOLD', 'On Hold'),
        ('CANCELLED', 'Cancelled'),
    ]

    organization = models.ForeignKey(
        Organization, 
        on_delete=models.CASCADE, 
        related_name='projects'
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='ACTIVE'
    )
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProjectManager()

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Project'
        verbose_name_plural = 'Projects'
        indexes = [
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['due_date']),
        ]

    def __str__(self):
        return f"{self.organization.name} - {self.name}"

    def get_task_count(self):
        return self.tasks.count()

    def get_completed_task_count(self):
        return self.tasks.filter(status='DONE').count()

    def get_completion_rate(self):
        total_tasks = self.get_task_count()
        if total_tasks == 0:
            return 0
        return round((self.get_completed_task_count() / total_tasks) * 100, 2)

    def get_overdue_tasks_count(self):
        return self.tasks.filter(
            due_date__lt=timezone.now(),
            status__in=['TODO', 'IN_PROGRESS']
        ).count()


class TaskManager(models.Manager):
    def for_project(self, project):
        """Get tasks for a specific project"""
        return self.filter(project=project)

    def for_organization(self, organization):
        """Get tasks for all projects in an organization"""
        return self.filter(project__organization=organization)

    def by_status(self, status, organization=None):
        """Get tasks by status, optionally filtered by organization"""
        qs = self.filter(status=status)
        if organization:
            qs = qs.filter(project__organization=organization)
        return qs


class Task(models.Model):
    TASK_STATUS_CHOICES = [
        ('TODO', 'To Do'),
        ('IN_PROGRESS', 'In Progress'),
        ('DONE', 'Done'),
        ('BLOCKED', 'Blocked'),
    ]

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('URGENT', 'Urgent'),
    ]

    project = models.ForeignKey(
        Project, 
        on_delete=models.CASCADE, 
        related_name='tasks'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, 
        choices=TASK_STATUS_CHOICES, 
        default='TODO'
    )
    priority = models.CharField(
        max_length=10, 
        choices=PRIORITY_CHOICES, 
        default='MEDIUM'
    )
    assignee_email = models.EmailField(blank=True)
    due_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TaskManager()

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Task'
        verbose_name_plural = 'Tasks'
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['assignee_email']),
            models.Index(fields=['due_date']),
        ]

    def __str__(self):
        return f"{self.project.name} - {self.title}"

    @property
    def is_overdue(self):
        if not self.due_date:
            return False
        
        # Handle timezone awareness properly
        now = timezone.now()
        due_date = self.due_date
        
        # If due_date is naive, make it timezone-aware using the current timezone
        if timezone.is_naive(due_date):
            due_date = timezone.make_aware(due_date)
        
        # If due_date is aware but now is naive (shouldn't happen with timezone.now())
        elif timezone.is_naive(now):
            now = timezone.make_aware(now)
        
        return due_date < now and self.status != 'DONE'

    def get_comments_count(self):
        return self.comments.count()


class TaskCommentManager(models.Manager):
    def for_task(self, task):
        """Get comments for a specific task"""
        return self.filter(task=task).order_by('created_at')

    def for_organization(self, organization):
        """Get all comments for tasks in an organization"""
        return self.filter(task__project__organization=organization)


class TaskComment(models.Model):
    task = models.ForeignKey(
        Task, 
        on_delete=models.CASCADE, 
        related_name='comments'
    )
    content = models.TextField()
    author_email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TaskCommentManager()

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Task Comment'
        verbose_name_plural = 'Task Comments'
        indexes = [
            models.Index(fields=['task', 'created_at']),
            models.Index(fields=['author_email']),
        ]

    def __str__(self):
        return f"Comment on {self.task.title} by {self.author_email}"