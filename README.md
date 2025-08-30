# Project Management System - Backend

A multi-tenant project management system built with Django and GraphQL, featuring organization-based data isolation and comprehensive project/task management capabilities.

## Features

### Core Functionality
- **Multi-tenant Architecture**: Organization-based data isolation
- **GraphQL API**: Complete CRUD operations with optimized queries
- **Project Management**: Create, update, and track projects with status indicators
- **Task Management**: Comprehensive task tracking with assignments and due dates
- **Comment System**: Task-based commenting and collaboration
- **Statistics**: Project and task completion metrics

### Data Models
- **Organization**: Multi-tenant isolation with slug-based routing
- **Project**: Organization-scoped projects with status tracking
- **Task**: Project-scoped tasks with priority and assignment
- **TaskComment**: Task-based commenting system

## Tech Stack

- **Backend**: Django 4.2.7
- **API**: GraphQL (Graphene-Django 3.1.5)
- **Database**: PostgreSQL
- **Authentication**: Django built-in (expandable)

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL
- Docker (optional)

### Installation

1. **Clone and Setup**
   ```bash
   git clone <repository-url>
   cd project_management_backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment Setup**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials
   ```

4. **Database Setup**
   ```bash
   # Option 1: Using Docker
   docker-compose up -d postgres
   
   # Option 2: Local PostgreSQL
   createdb project_management
   ```

5. **Django Setup**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. **Run Server**
   ```bash
   python manage.py runserver
   ```

The GraphQL endpoint will be available at: `http://localhost:8000/graphql/`

## API Documentation

### GraphQL Schema

#### Core Types

```graphql
type Organization {
  id: ID!
  name: String!
  slug: String!
  contactEmail: String!
  projectsCount: Int
  activeProjectsCount: Int
  createdAt: DateTime!
}

type Project {
  id: ID!
  organization: Organization!
  name: String!
  description: String
  status: String!
  dueDate: Date
  taskCount: Int
  completionRate: Float
  overdueTasksCount: Int
}

type Task {
  id: ID!
  project: Project!
  title: String!
  description: String
  status: String!
  priority: String!
  assigneeEmail: String
  dueDate: DateTime
  isOverdue: Boolean
  commentsCount: Int
}

type TaskComment {
  id: ID!
  task: Task!
  content: String!
  authorEmail: String!
  createdAt: DateTime!
}
```

#### Sample Queries

**Get Organization Projects**
```graphql
query {
  projects(organizationSlug: "my-org") {
    id
    name
    status
    taskCount
    completionRate
    tasks {
      id
      title
      status
      assigneeEmail
    }
  }
}
```

**Get Project Statistics**
```graphql
query {
  projectStats(organizationSlug: "my-org") {
    totalProjects
    activeProjects
    totalTasks
    completedTasks
    overallCompletionRate
    overdueTasksCount
  }
}
```

#### Sample Mutations

**Create Project**
```graphql
mutation {
  createProject(
    organizationSlug: "my-org"
    name: "New Project"
    description: "Project description"
    status: "ACTIVE"
    dueDate: "2024-12-31"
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
```

**Create Task**
```graphql
mutation {
  createTask(
    projectId: "1"
    organizationSlug: "my-org"
    title: "New Task"
    description: "Task description"
    priority: "HIGH"
    assigneeEmail: "user@example.com"
    dueDate: "2024-12-15T10:00:00"
  ) {
    success
    errors
    task {
      id
      title
      status
      priority
    }
  }
}
```

## Multi-Tenancy

The system implements organization-based multi-tenancy:

- **Data Isolation**: All queries are scoped to an organization via `organizationSlug`
- **Security**: Cross-organization data access is prevented at the model level
- **Scalability**: Efficient database queries with proper indexing

### Organization Slug Routing

All operations require an `organizationSlug` parameter:
```graphql
# Correct - organization scoped
projects(organizationSlug: "acme-corp") { ... }

# This prevents cross-org data leakage
```

## Database Schema

### Key Relationships
- Organization (1) → Projects (N)
- Project (1) → Tasks (N)
- Task (1) → Comments (N)

### Indexes
- `organization_slug` (unique)
- `project.organization_id + project.status`
- `task.project_id + task.status`
- `task.assignee_email`
- `task.due_date`

## Testing

```bash
# Run all tests
python manage.py test

# Run specific test modules
python manage.py test tests.test_models
python manage.py test tests.test_schema

# Run with coverage
pip install coverage
coverage run --source='.' manage.py test
coverage html
```

## Docker Deployment

```bash
# Build and run
docker-compose up --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser
```

## Architecture Decisions

### 1. GraphQL over REST
- **Single endpoint** for all operations
- **Flexible queries** - fetch exactly what you need
- **Strong typing** with automatic schema validation
- **Real-time ready** for future subscriptions

### 2. Multi-tenancy Strategy
- **Slug-based isolation** instead of subdomain routing
- **Row-level security** through organization filtering
- **Shared database** for cost efficiency
- **Scalable** to thousands of organizations

### 3. Model Design
- **Denormalized stats** (task_count, completion_rate) for performance
- **Soft relationships** (email-based assignment vs User FK)
- **Flexible status** choices for different workflows
- **Audit trails** with created_at/updated_at

## Performance Considerations

- Database indexes on frequently queried fields
- `select_related()` and `prefetch_related()` in admin and managers
- Cached computed properties where appropriate
- Efficient GraphQL resolvers to prevent N+1 queries

## Security Features

- Organization-scoped data access
- Input validation on all mutations
- CORS configuration for frontend integration
- SQL injection prevention through Django ORM

## Future Enhancements

- **Authentication**: JWT/OAuth integration
- **Real-time Updates**: GraphQL subscriptions
- **File Uploads**: Task attachments
- **Advanced Permissions**: Role-based access control
- **Notifications**: Email/webhook integrations
- **Analytics**: Advanced reporting and dashboards

## API Examples

Access the GraphQL playground at `http://localhost:8000/graphql/` to explore the full API interactively.

### Sample Data Setup

```python
# Create via Django shell
python manage.py shell

from core.models import Organization, Project, Task

# Create organization
org = Organization.objects.create(
    name="Acme Corp", 
    contact_email="admin@acme.com"
)

# Create project
project = Project.objects.create(
    organization=org,
    name="Website Redesign",
    description="Complete website overhaul",
    status="ACTIVE"
)