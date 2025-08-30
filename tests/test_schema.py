from django.test import TestCase
from graphene.test import Client
from core.schema import schema
from core.models import Organization, Project, Task, TaskComment


class GraphQLSchemaTest(TestCase):
    def setUp(self):
        self.client = Client(schema)
        
        # Create test data
        self.org = Organization.objects.create(
            name="Test Organization",
            slug="test-org",
            contact_email="test@example.com"
        )
        
        self.project = Project.objects.create(
            organization=self.org,
            name="Test Project",
            description="Test Description",
            status="ACTIVE"
        )
        
        self.task = Task.objects.create(
            project=self.project,
            title="Test Task",
            description="Test Task Description",
            status="TODO",
            assignee_email="assignee@example.com"
        )
        
        self.comment = TaskComment.objects.create(
            task=self.task,
            content="Test comment",
            author_email="author@example.com"
        )

    def test_organizations_query(self):
        query = '''
            query {
                organizations {
                    id
                    name
                    slug
                    contactEmail
                    projectsCount
                }
            }
        '''
        
        result = self.client.execute(query)
        self.assertIsNone(result.get('errors'))
        
        organizations = result['data']['organizations']
        self.assertEqual(len(organizations), 1)
        self.assertEqual(organizations[0]['name'], "Test Organization")
        self.assertEqual(organizations[0]['projectsCount'], 1)

    def test_organization_query(self):
        query = '''
            query {
                organization(slug: "test-org") {
                    id
                    name
                    slug
                    contactEmail
                    activeProjectsCount
                }
            }
        '''
        
        result = self.client.execute(query)
        self.assertIsNone(result.get('errors'))
        
        organization = result['data']['organization']
        self.assertEqual(organization['name'], "Test Organization")
        self.assertEqual(organization['slug'], "test-org")

    def test_projects_query(self):
        query = '''
            query {
                projects(organizationSlug: "test-org") {
                    id
                    name
                    status
                    taskCount
                    completionRate
                }
            }
        '''
        
        result = self.client.execute(query)
        self.assertIsNone(result.get('errors'))
        
        projects = result['data']['projects']
        self.assertEqual(len(projects), 1)
        self.assertEqual(projects[0]['name'], "Test Project")
        self.assertEqual(projects[0]['taskCount'], 1)

    def test_tasks_query(self):
        query = '''
            query {
                tasks(organizationSlug: "test-org") {
                    id
                    title
                    status
                    assigneeEmail
                    commentsCount
                }
            }
        '''
        
        result = self.client.execute(query)
        self.assertIsNone(result.get('errors'))
        
        tasks = result['data']['tasks']
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['title'], "Test Task")
        self.assertEqual(tasks[0]['commentsCount'], 1)

    def test_project_stats_query(self):
        query = '''
            query {
                projectStats(organizationSlug: "test-org") {
                    totalProjects
                    activeProjects
                    totalTasks
                    completedTasks
                    overallCompletionRate
                }
            }
        '''
        
        result = self.client.execute(query)
        self.assertIsNone(result.get('errors'))
        
        stats = result['data']['projectStats']
        self.assertEqual(stats['totalProjects'], 1)
        self.assertEqual(stats['activeProjects'], 1)
        self.assertEqual(stats['totalTasks'], 1)
        self.assertEqual(stats['completedTasks'], 0)

    def test_create_project_mutation(self):
        mutation = '''
            mutation {
                createProject(
                    organizationSlug: "test-org"
                    name: "New Project"
                    description: "New Project Description"
                    status: "ACTIVE"
                ) {
                    success
                    errors
                    project {
                        id
                        name
                        status
                    }
                }
            }
        '''
        
        result = self.client.execute(mutation)
        self.assertIsNone(result.get('errors'))
        
        create_project = result['data']['createProject']
        self.assertTrue(create_project['success'])
        self.assertEqual(create_project['errors'], [])
        self.assertEqual(create_project['project']['name'], "New Project")

    def test_create_task_mutation(self):
        mutation = f'''
            mutation {{
                createTask(
                    projectId: "{self.project.id}"
                    organizationSlug: "test-org"
                    title: "New Task"
                    description: "New Task Description"
                    status: "TODO"
                    assigneeEmail: "newassignee@example.com"
                ) {{
                    success
                    errors
                    task {{
                        id
                        title
                        status
                        assigneeEmail
                    }}
                }}
            }}
        '''
        
        result = self.client.execute(mutation)
        self.assertIsNone(result.get('errors'))
        
        create_task = result['data']['createTask']
        self.assertTrue(create_task['success'])
        self.assertEqual(create_task['errors'], [])
        self.assertEqual(create_task['task']['title'], "New Task")

    def test_add_task_comment_mutation(self):
        mutation = f'''
            mutation {{
                addTaskComment(
                    taskId: "{self.task.id}"
                    organizationSlug: "test-org"
                    content: "New comment"
                    authorEmail: "newcomment@example.com"
                ) {{
                    success
                    errors
                    comment {{
                        id
                        content
                        authorEmail
                    }}
                }}
            }}
        '''
        
        result = self.client.execute(mutation)
        self.assertIsNone(result.get('errors'))
        
        add_comment = result['data']['addTaskComment']
        self.assertTrue(add_comment['success'])
        self.assertEqual(add_comment['errors'], [])
        self.assertEqual(add_comment['comment']['content'], "New comment")

    def test_invalid_organization_slug(self):
        query = '''
            query {
                projects(organizationSlug: "invalid-org") {
                    id
                    name
                }
            }
        '''
        
        result = self.client.execute(query)
        self.assertIsNone(result.get('errors'))
        
        projects = result['data']['projects']
        self.assertEqual(len(projects), 0)