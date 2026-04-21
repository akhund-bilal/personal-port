# RestoFlow AI Engine

Self-healing development system for the RestoFlow SaaS platform.

## Architecture

```
ai-engine/
├── orchestrator.py      # Main coordination loop
├── agents/
│   ├── debugger.py      # Analyzes failures, generates patches
│   ├── reviewer.py      # Validates patches before application
│   └── tester.py        # Runs tests, analyzes coverage
├── prompts/             # AI prompt templates
├── patches/             # Generated patches storage
└── logs/                # Execution logs
```

## How It Works

1. **Test Execution**: Runs pytest suite on code changes
2. **Failure Analysis**: Debugger agent analyzes test failures
3. **Patch Generation**: Creates minimal, targeted fixes
4. **Safety Review**: Reviewer agent validates patches against security rules
5. **Patch Application**: Safe patches are applied via git
6. **Verification**: Tests re-run to confirm fix
7. **Deployment**: If all tests pass, deployment proceeds

## Safety Features

### Forbidden Operations (Auto-Reject)
- `DROP TABLE/DATABASE` - Database destruction
- `TRUNCATE` - Data truncation
- Unconditional `DELETE FROM` - Mass deletion
- Authentication bypass attempts
- Tenant isolation breaches
- Payment manipulation

### Required Patterns (Context-Aware)
- Database operations must have error handling
- Auth changes must include proper token handling
- Tenant operations must reference tenant_id

### Risk Assessment
- **Low**: Simple bug fixes, logging additions
- **Medium**: Schema modifications, new features
- **High**: Auth changes, payment logic, multi-tenant boundaries
- **Critical**: Auto-rejected, requires human review

## Usage

### Local Development

```bash
# Run the self-healing loop
cd /workspace
python ai-engine/orchestrator.py

# Run specific agent
python ai-engine/agents/debugger.py test_output.txt
python ai-engine/agents/reviewer.py patch.diff
python ai-engine/agents/tester.py run
python ai-engine/agents/tester.py coverage
```

### CI/CD Integration

The self-healing pipeline automatically runs on:
- Push to main/develop branches
- Pull requests
- Manual trigger via GitHub Actions

## Configuration

### Environment Variables

```bash
# Orchestrator settings
MAX_RETRIES=5              # Maximum healing attempts
WORKSPACE_DIR=/workspace   # Project root
LOG_LEVEL=INFO            # Logging verbosity

# Agent settings
RISK_THRESHOLD=medium     # Max auto-apply risk level
COVERAGE_THRESHOLD=80     # Minimum test coverage %
```

### Custom Rules

Edit `ai-engine/agents/reviewer.py` to add custom forbidden/required patterns:

```python
self.forbidden_patterns = [
    (r"your_pattern", "Your warning message"),
]

self.required_patterns = {
    "your_context": [
        (r"required_pattern", "Requirement message"),
    ]
}
```

## Test Suite

### Running Tests

```bash
# All tests
pytest backend/tests/ -v

# Specific module
pytest backend/tests/test_auth.py -v

# With coverage
pytest backend/tests/ --cov=. --cov-report=html
```

### Writing Tests

Tests follow this structure:

```python
def test_feature_success(client, auth_token):
    """Test successful operation."""
    response = client.post(
        "/api/v1/endpoint",
        json={"data": "value"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert response.status_code == 201
    assert "expected_field" in response.json()
```

## Logs

Logs are stored in `ai-engine/logs/`:

- `orchestrator.log` - Main orchestration events
- `debugger.log` - Debug analysis details
- `reviewer.log` - Patch review decisions
- `tester.log` - Test execution results

## Patches

Generated patches are stored in `ai-engine/patches/` with naming convention:
`YYYYMMDD_HHMMSS_fix_attempt_N.patch`

Patches can be:
- Manually reviewed before application
- Rolled back if issues discovered
- Used as audit trail

## Extending the AI Engine

### Adding New Agents

1. Create agent in `ai-engine/agents/new_agent.py`
2. Implement standard interface:
   ```python
   def process(input_data) -> Dict[str, Any]:
       """Process input and return result."""
       pass
   ```
3. Import in orchestrator
4. Add to healing cycle

### Custom Prompts

Add prompt templates in `ai-engine/prompts/`:

```txt
# debug_prompt.txt
You are a senior backend engineer...

Context:
- Backend: FastAPI
- DB: PostgreSQL
- Multi-tenancy via tenant_id

Task:
1. Analyze the failure
2. Identify root cause
3. Suggest minimal fix

Output format:
- Root cause
- Patch (unified diff)
- Risk level
```

## Security Considerations

1. **Never commit patches with secrets**
2. **Review high-risk patches manually**
3. **Maintain audit log of all changes**
4. **Test in staging before production**
5. **Keep human oversight for critical systems**

## Troubleshooting

### Orchestrator fails to start
```bash
# Check Python path
export PYTHONPATH=/workspace

# Verify dependencies
pip install -r backend/requirements.txt
```

### Patches not applying
```bash
# Check git status
git status

# Verify clean working directory
git diff
```

### Tests timing out
```bash
# Increase timeout in orchestrator.py
timeout=600  # 10 minutes
```

## Future Enhancements

- [ ] LLM integration for smarter debugging
- [ ] Automatic test generation
- [ ] Performance regression detection
- [ ] Production error monitoring integration
- [ ] Slack/Teams notifications
- [ ] Rollback automation
- [ ] A/B testing for patches
