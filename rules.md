# Project Rules & Standards

## Core Principles
- **Clean, readable, maintainable code only**
- **Strict separation of concerns**
- **Reusability over duplication**
- **Explicit structure over assumptions**
- **No unnecessary complexity**
- **Code should explain itself through naming**

## Global Code Rules
- ❌ No unnecessary inline comments
- ❌ No commented-out code
- ❌ No unused imports, variables, or functions
- ❌ No magic values without constants
- ✅ Follow PEP8 strictly
- ✅ Use clear, descriptive naming
- ✅ One responsibility per function
- ✅ Small, focused functions and files

## App-Level Folder Structure
Each Django app must follow this structure:

```text
app_name/
├── views/
│   ├── page_views/
│   │   ├── __init__.py
│   │   └── page_name.py
│   ├── api_views/
│   │   ├── __init__.py
│   │   └── page_name_api.py
│   └── __init__.py
│
├── urls/
│   ├── page_urls/
│   │   ├── __init__.py
│   │   └── page_name_urls.py
│   ├── api_urls/
│   │   ├── __init__.py
│   │   └── page_name_api_urls.py
│   └── __init__.py
│
├── services/
│   ├── __init__.py
│   └── page_name_service.py
│
├── templates/
│   └── app_name/
│       └── page_name.html
│
├── static/
│   └── app_name/
│       ├── css/
│       │   └── page_name.css
│       └── js/
│           └── page_name.js
│
├── models.py
├── serializers.py (only if APIs exist)
├── admin.py
├── apps.py
└── tests/
    └── test_*.py
```

## File Responsibility Rules
**One Page / Feature = One File**

Each page must have:
- one page view file
- one API view file (if APIs exist)
- one service file
- one HTML file
- one CSS file
- one JS file

❌ **Do not mix logic from multiple pages in one file**

## Views Rules

### Page Views (`views/page_views/`)
Each file handles one page only.
**Responsibilities:**
- request validation
- calling services or APIs
- rendering templates

❌ **No business logic**
❌ **No database-heavy logic**
❌ **No API response formatting**

### API Views (`views/api_views/`)
Each file handles APIs for one page / feature.
**APIs must:**
- return JSON only
- use proper HTTP status codes
- validate request data

**API views should primarily:**
- call service-layer functions
- handle request/response mapping

❌ **No HTML rendering**
❌ **No business logic inside views**

## Services Rules (`services/`)
Each file contains logic for one page / feature.
Services are mainly connected to API views.
**Responsibilities:**
- business rules
- database interaction
- validations
- workflows

❌ **No request or response objects** 
❌ **No template rendering**
❌ **No HTTP logic**

## URLs Rules

### Page URLs (`urls/page_urls/`)
- One file per page
- URL files should define routes only and reference page views
- URL names must be:
    - lowercase
    - hyphen-separated
    - descriptive

### API URLs (`urls/api_urls/`)
- One file per page / feature
- Reference API views only
- API paths must be prefixed clearly (example: `api/`)

## Templates Rules (HTML)
- HTML files must contain structure only
- ❌ No inline CSS
- ❌ No inline JavaScript
- ❌ No heavy logic
- Use template inheritance
- Keep templates minimal and readable

## CSS Rules
- One CSS file per page
- Page-specific styles only
- **Shared styles** go in: `static/common/css/`
- Avoid deeply nested selectors
- Use class-based styling only

## JavaScript Rules
- One JS file per page
- No inline scripts
- Page-specific logic only
- **Shared utilities** go in: `static/common/js/`

### Reusable Frontend Utilities
Reusable scripts must be created and reused for:
- Toast notifications
- Confirmation dialogs
- Alert modals
- Common API request helpers
- Form validation helpers

Reusable scripts must be:
- generic
- configurable
- framework-agnostic

## API Response Structure
All APIs must return structured JSON:
```json
{
  "success": true,
  "data": {},
  "message": ""
}
```

## Error Handling Rules
- Handle expected errors gracefully
- Never expose internal exceptions to users
- APIs must return meaningful error messages
- Log errors properly

## Security Rules
- CSRF protection enabled
- Validate permissions explicitly
- Never trust client input
- No hardcoded secrets
- Use Django authentication & authorization

## Testing Rules
- Tests must focus on:
    - services
    - APIs
- Use descriptive test names
- Tests must be isolated and repeatable

## Performance Rules
- Avoid unnecessary database queries
- Use `select_related` / `prefetch_related` when required
- No premature optimization

## Final Enforcement Rule
If generated code:
- mixes concerns
- breaks folder structure
- adds unnecessary comments
- duplicates logic
- violates HTML/CSS/JS separation

**It must be rewritten immediately to comply with this file.**
