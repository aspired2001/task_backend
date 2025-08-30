import graphene
from graphene_django import DjangoObjectType
from graphene_django.filter import DjangoFilterConnectionField
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Organization, Project, Task, TaskComment
import logging


logger = logging.getLogger(__name__)

# GraphQL Types
class OrganizationType(DjangoObjectType):
    projects_count = graphene.Int()
    active_projects_count = graphene.Int()
    
    class Meta:
        model = Organization
        fields = '__all__'
    
    def resolve_projects_count(self, info):
        return self.get_projects_count()
    
    def resolve_active_projects_count(self, info):
        return self.get_active_projects_count()


class ProjectType(DjangoObjectType):
    task_count = graphene.Int()
    completed_task_count = graphene.Int()
    completion_rate = graphene.Float()
    overdue_tasks_count = graphene.Int()
    
    class Meta:
        model = Project
        fields = '__all__'
    
    def resolve_task_count(self, info):
        return self.get_task_count()
    
    def resolve_completed_task_count(self, info):
        return self.get_completed_task_count()
    
    def resolve_completion_rate(self, info):
        return self.get_completion_rate()
    
    def resolve_overdue_tasks_count(self, info):
        return self.get_overdue_tasks_count()


class TaskType(DjangoObjectType):
    is_overdue = graphene.Boolean()
    comments_count = graphene.Int()
    
    class Meta:
        model = Task
        fields = '__all__'
    
    def resolve_is_overdue(self, info):
        return self.is_overdue
    
    def resolve_comments_count(self, info):
        return self.get_comments_count()


class TaskCommentType(DjangoObjectType):
    class Meta:
        model = TaskComment
        fields = '__all__'


class ProjectStatsType(graphene.ObjectType):
    total_projects = graphene.Int()
    active_projects = graphene.Int()
    completed_projects = graphene.Int()
    total_tasks = graphene.Int()
    completed_tasks = graphene.Int()
    overdue_tasks = graphene.Int()
    overall_completion_rate = graphene.Float()


# Input Types
class CreateProjectInput(graphene.InputObjectType):
    organization_slug = graphene.String(required=True)
    name = graphene.String(required=True)
    description = graphene.String()
    status = graphene.String()
    due_date = graphene.Date()


class UpdateProjectInput(graphene.InputObjectType):
    id = graphene.ID(required=True)
    organization_slug = graphene.String(required=True)
    name = graphene.String()
    description = graphene.String()
    status = graphene.String()
    due_date = graphene.Date()


class CreateTaskInput(graphene.InputObjectType):
    project_id = graphene.ID(required=True)
    organization_slug = graphene.String(required=True)
    title = graphene.String(required=True)
    description = graphene.String()
    status = graphene.String()
    priority = graphene.String()
    assignee_email = graphene.String()
    due_date = graphene.DateTime()


class UpdateTaskInput(graphene.InputObjectType):
    id = graphene.ID(required=True)
    organization_slug = graphene.String(required=True)
    title = graphene.String()
    description = graphene.String()
    status = graphene.String()
    priority = graphene.String()
    assignee_email = graphene.String()
    due_date = graphene.DateTime()


# Queries
class Query(graphene.ObjectType):
    # Organization queries
    organizations = graphene.List(OrganizationType)
    organization = graphene.Field(OrganizationType, slug=graphene.String(required=True))
    
    # Project queries
    projects = graphene.List(
        ProjectType, 
        organization_slug=graphene.String(required=True),
        status=graphene.String()
    )
    project = graphene.Field(
        ProjectType, 
        id=graphene.ID(required=True),
        organization_slug=graphene.String(required=True)
    )
    
    # Task queries
    tasks = graphene.List(
        TaskType,
        project_id=graphene.ID(),
        organization_slug=graphene.String(required=True),
        status=graphene.String(),
        assignee_email=graphene.String()
    )
    task = graphene.Field(
        TaskType,
        id=graphene.ID(required=True),
        organization_slug=graphene.String(required=True)
    )
    
    # Comment queries
    task_comments = graphene.List(
        TaskCommentType,
        task_id=graphene.ID(required=True),
        organization_slug=graphene.String(required=True)
    )
    
    # Statistics
    project_stats = graphene.Field(
        ProjectStatsType,
        organization_slug=graphene.String(required=True)
    )

    def resolve_organizations(self, info):
        """Get all active organizations with better logging"""
        try:
            organizations = Organization.objects.filter(is_active=True).order_by('name')
            logger.info(f"Retrieved {organizations.count()} active organizations")
            for org in organizations:
                logger.debug(f"  - {org.name} (slug: '{org.slug}', projects: {org.get_projects_count()})")
            return organizations
        except Exception as e:
            logger.error(f"Error retrieving organizations: {e}")
            return []

    def resolve_organization(self, info, slug):
        """Get organization by slug with detailed error handling"""
        try:
            logger.info(f"Looking for organization with slug: '{slug}'")
            org = Organization.objects.get(slug=slug, is_active=True)
            logger.info(f"Found organization: {org.name} (ID: {org.id})")
            return org
        except Organization.DoesNotExist:
            logger.warning(f"Organization not found with slug '{slug}'")
            # List available organizations for debugging
            available_slugs = list(Organization.objects.filter(is_active=True).values_list('slug', flat=True))
            logger.info(f"Available organization slugs: {available_slugs}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error retrieving organization '{slug}': {e}")
            return None

    def resolve_projects(self, info, organization_slug, status=None):
        """Get projects with comprehensive error handling and debugging"""
        try:
            logger.info(f"Fetching projects for organization: '{organization_slug}', status: {status}")
            
            # Check if organization exists
            try:
                org = Organization.objects.get(slug=organization_slug, is_active=True)
                logger.info(f"Found organization: {org.name} (ID: {org.id})")
            except Organization.DoesNotExist:
                logger.error(f"Organization with slug '{organization_slug}' does not exist or is inactive")
                
                # Provide debugging information
                all_orgs = Organization.objects.all()
                active_orgs = Organization.objects.filter(is_active=True)
                
                logger.info(f"Total organizations in database: {all_orgs.count()}")
                logger.info(f"Active organizations: {active_orgs.count()}")
                
                if all_orgs.exists():
                    logger.info("All organizations:")
                    for o in all_orgs:
                        logger.info(f"  - '{o.slug}' ({o.name}) - Active: {o.is_active}")
                
                # Check for similar slugs (case-insensitive)
                similar_orgs = Organization.objects.filter(
                    slug__icontains=organization_slug.lower()
                )
                if similar_orgs.exists():
                    logger.info(f"Similar organization slugs found:")
                    for o in similar_orgs:
                        logger.info(f"  - '{o.slug}' ({o.name})")
                
                return []
            
            # Get projects for this organization
            qs = Project.objects.filter(organization=org)
            if status:
                qs = qs.filter(status=status.upper())
            
            projects = list(qs.order_by('-created_at'))
            logger.info(f"Found {len(projects)} projects for organization '{organization_slug}'")
            
            if projects:
                logger.debug("Projects found:")
                for project in projects[:5]:  # Log first 5 projects
                    logger.debug(f"  - {project.name} ({project.status}) - {project.created_at}")
            
            return projects
            
        except Exception as e:
            logger.error(f"Unexpected error in resolve_projects: {e}", exc_info=True)
            return []

    def resolve_project(self, info, id, organization_slug):
        try:
            logger.info(f"Looking for project {id} in organization '{organization_slug}'")
            org = Organization.objects.get(slug=organization_slug)
            project = Project.objects.filter(organization=org, id=id).first()
            if project:
                logger.info(f"Found project: {project.name}")
            else:
                logger.warning(f"Project {id} not found in organization '{organization_slug}'")
            return project
        except Organization.DoesNotExist:
            logger.error(f"Organization not found: {organization_slug}")
            return None
        except Exception as e:
            logger.error(f"Error in resolve_project: {e}")
            return None

    def resolve_tasks(self, info, organization_slug, project_id=None, status=None, assignee_email=None):
        try:
            org = Organization.objects.get(slug=organization_slug)
            qs = Task.objects.filter(project__organization=org)
            
            if project_id:
                qs = qs.filter(project_id=project_id)
            if status:
                qs = qs.filter(status=status)
            if assignee_email:
                qs = qs.filter(assignee_email=assignee_email)
            
            tasks = list(qs)
            logger.info(f"Found {len(tasks)} tasks for organization '{organization_slug}'")
            return tasks
        except Organization.DoesNotExist:
            logger.error(f"Organization not found: {organization_slug}")
            return []
        except Exception as e:
            logger.error(f"Error in resolve_tasks: {e}")
            return []

    def resolve_task(self, info, id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug)
            return Task.objects.filter(project__organization=org, id=id).first()
        except Organization.DoesNotExist:
            logger.error(f"Organization not found: {organization_slug}")
            return None
        except Exception as e:
            logger.error(f"Error in resolve_task: {e}")
            return None

    def resolve_task_comments(self, info, task_id, organization_slug):
        try:
            org = Organization.objects.get(slug=organization_slug)
            task = Task.objects.filter(project__organization=org, id=task_id).first()
            if task:
                return TaskComment.objects.filter(task=task).order_by('created_at')
            return []
        except Organization.DoesNotExist:
            logger.error(f"Organization not found: {organization_slug}")
            return []
        except Exception as e:
            logger.error(f"Error in resolve_task_comments: {e}")
            return []

    def resolve_project_stats(self, info, organization_slug):
        """Get project statistics with error handling"""
        try:
            logger.info(f"Fetching project stats for organization: '{organization_slug}'")
            
            org = Organization.objects.get(slug=organization_slug, is_active=True)
            projects = Project.objects.filter(organization=org)
            tasks = Task.objects.filter(project__organization=org)
            
            total_projects = projects.count()
            active_projects = projects.filter(status='ACTIVE').count()
            completed_projects = projects.filter(status='COMPLETED').count()
            total_tasks = tasks.count()
            completed_tasks = tasks.filter(status='DONE').count()
            overdue_tasks = tasks.filter(
                due_date__lt=timezone.now(),
                status__in=['TODO', 'IN_PROGRESS']
            ).count()
            
            overall_completion_rate = 0
            if total_tasks > 0:
                overall_completion_rate = round((completed_tasks / total_tasks) * 100, 2)
            
            logger.info(f"Stats for '{organization_slug}': {total_projects} projects, {total_tasks} tasks")
            
            return ProjectStatsType(
                total_projects=total_projects,
                active_projects=active_projects,
                completed_projects=completed_projects,
                total_tasks=total_tasks,
                completed_tasks=completed_tasks,
                overdue_tasks=overdue_tasks,
                overall_completion_rate=overall_completion_rate
            )
        except Organization.DoesNotExist:
            logger.error(f"Organization '{organization_slug}' not found for stats")
            return ProjectStatsType(
                total_projects=0, active_projects=0, completed_projects=0,
                total_tasks=0, completed_tasks=0, overdue_tasks=0,
                overall_completion_rate=0
            )
        except Exception as e:
            logger.error(f"Error calculating project stats for '{organization_slug}': {e}")
            return None


# Mutations
class CreateProject(graphene.Mutation):
    class Arguments:
        input = CreateProjectInput(required=True)

    project = graphene.Field(ProjectType)
    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, input):
        try:
            logger.info(f"Creating project '{input.name}' for organization '{input.organization_slug}'")
            
            # Check if organization exists with detailed logging
            try:
                organization = Organization.objects.get(slug=input.organization_slug, is_active=True)
                logger.info(f"Found organization: {organization.name} (ID: {organization.id})")
            except Organization.DoesNotExist:
                logger.error(f"Organization with slug '{input.organization_slug}' not found or inactive")
                
                # Provide available organizations in error response for debugging
                available_orgs = Organization.objects.filter(is_active=True).values_list('slug', 'name')
                available_list = [f"{slug} ({name})" for slug, name in available_orgs]
                
                error_msg = f"Organization with slug '{input.organization_slug}' not found"
                if available_list:
                    error_msg += f". Available organizations: {', '.join(available_list)}"
                
                return CreateProject(
                    project=None, 
                    success=False, 
                    errors=[error_msg]
                )
            
            # Validate status if provided
            valid_statuses = ['ACTIVE', 'COMPLETED', 'ON_HOLD', 'CANCELLED']
            status = (input.status or 'ACTIVE').upper()
            if status not in valid_statuses:
                return CreateProject(
                    project=None,
                    success=False,
                    errors=[f"Invalid status '{status}'. Valid options: {', '.join(valid_statuses)}"]
                )
            
            # Create project
            project = Project.objects.create(
                organization=organization,
                name=input.name,
                description=input.description or "",
                status=status,
                due_date=input.due_date
            )
            
            logger.info(f"Successfully created project '{project.name}' (ID: {project.id}) for organization '{organization.slug}'")
            return CreateProject(project=project, success=True, errors=[])
            
        except Exception as e:
            logger.error(f"Unexpected error creating project: {e}", exc_info=True)
            return CreateProject(
                project=None, 
                success=False, 
                errors=[f"An unexpected error occurred: {str(e)}"]
            )


class UpdateProject(graphene.Mutation):
    class Arguments:
        input = UpdateProjectInput(required=True)

    project = graphene.Field(ProjectType)
    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, input):
        try:
            logger.info(f"Updating project {input.id} for organization '{input.organization_slug}'")
            
            org = Organization.objects.get(slug=input.organization_slug)
            project = Project.objects.filter(organization=org, id=input.id).first()
            
            if not project:
                return UpdateProject(project=None, success=False, errors=["Project not found"])
            
            # Update fields if provided
            if input.name is not None:
                project.name = input.name
            if input.description is not None:
                project.description = input.description
            if input.status is not None:
                project.status = input.status
            if input.due_date is not None:
                project.due_date = input.due_date
            
            project.save()
            logger.info(f"Updated project '{project.name}'")
            return UpdateProject(project=project, success=True, errors=[])
        except Organization.DoesNotExist:
            logger.error(f"Organization not found: {input.organization_slug}")
            return UpdateProject(project=None, success=False, errors=["Organization not found"])
        except Exception as e:
            logger.error(f"Error updating project: {e}")
            return UpdateProject(project=None, success=False, errors=[str(e)])


class CreateTask(graphene.Mutation):
    class Arguments:
        input = CreateTaskInput(required=True)

    task = graphene.Field(TaskType)
    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, input):
        try:
            org = Organization.objects.get(slug=input.organization_slug)
            project = Project.objects.filter(organization=org, id=input.project_id).first()
            
            if not project:
                return CreateTask(task=None, success=False, errors=["Project not found"])
            
            task = Task.objects.create(
                project=project,
                title=input.title,
                description=input.description or '',
                status=input.status or 'TODO',
                priority=input.priority or 'MEDIUM',
                assignee_email=input.assignee_email or '',
                due_date=input.due_date
            )
            logger.info(f"Created task '{task.title}' for project '{project.name}'")
            return CreateTask(task=task, success=True, errors=[])
        except Organization.DoesNotExist:
            return CreateTask(task=None, success=False, errors=["Organization not found"])
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            return CreateTask(task=None, success=False, errors=[str(e)])


class UpdateTask(graphene.Mutation):
    class Arguments:
        input = UpdateTaskInput(required=True)

    task = graphene.Field(TaskType)
    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, input):
        try:
            org = Organization.objects.get(slug=input.organization_slug)
            task = Task.objects.filter(project__organization=org, id=input.id).first()
            
            if not task:
                return UpdateTask(task=None, success=False, errors=["Task not found"])
            
            # Update fields if provided
            if input.title is not None:
                task.title = input.title
            if input.description is not None:
                task.description = input.description
            if input.status is not None:
                task.status = input.status
            if input.priority is not None:
                task.priority = input.priority
            if input.assignee_email is not None:
                task.assignee_email = input.assignee_email
            if input.due_date is not None:
                task.due_date = input.due_date
            
            task.save()
            logger.info(f"Updated task '{task.title}'")
            return UpdateTask(task=task, success=True, errors=[])
        except Organization.DoesNotExist:
            return UpdateTask(task=None, success=False, errors=["Organization not found"])
        except Exception as e:
            logger.error(f"Error updating task: {e}")
            return UpdateTask(task=None, success=False, errors=[str(e)])


class AddTaskComment(graphene.Mutation):
    class Arguments:
        task_id = graphene.ID(required=True)
        organization_slug = graphene.String(required=True)
        content = graphene.String(required=True)
        author_email = graphene.String(required=True)

    comment = graphene.Field(TaskCommentType)
    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, task_id, organization_slug, content, author_email):
        try:
            org = Organization.objects.get(slug=organization_slug)
            task = Task.objects.filter(project__organization=org, id=task_id).first()
            
            if not task:
                return AddTaskComment(comment=None, success=False, errors=["Task not found"])
            
            comment = TaskComment.objects.create(
                task=task,
                content=content,
                author_email=author_email
            )
            return AddTaskComment(comment=comment, success=True, errors=[])
        except Organization.DoesNotExist:
            return AddTaskComment(comment=None, success=False, errors=["Organization not found"])
        except Exception as e:
            logger.error(f"Error adding comment: {e}")
            return AddTaskComment(comment=None, success=False, errors=[str(e)])


class CreateOrganization(graphene.Mutation):
    class Arguments:
        name = graphene.String(required=True)
        contact_email = graphene.String(required=True)
        slug = graphene.String()

    organization = graphene.Field(OrganizationType)
    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    def mutate(self, info, name, contact_email, slug=None):
        try:
            organization = Organization.objects.create(
                name=name,
                contact_email=contact_email,
                slug=slug  # Will be auto-generated if not provided
            )
            logger.info(f"Created organization '{organization.name}' with slug '{organization.slug}'")
            return CreateOrganization(organization=organization, success=True, errors=[])
        except Exception as e:
            logger.error(f"Error creating organization: {e}")
            return CreateOrganization(organization=None, success=False, errors=[str(e)])


class Mutation(graphene.ObjectType):
    create_organization = CreateOrganization.Field()
    create_project = CreateProject.Field()
    update_project = UpdateProject.Field()
    create_task = CreateTask.Field()
    update_task = UpdateTask.Field()
    add_task_comment = AddTaskComment.Field()


# Schema
schema = graphene.Schema(query=Query, mutation=Mutation)