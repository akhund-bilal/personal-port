"""
Reviewer Agent for RestoFlow Self-Healing System

Validates patches before application to prevent:
- Security vulnerabilities
- Tenant isolation breaches
- Data loss operations
- Breaking API contracts
- Performance degradation
"""

import logging
import re
from typing import Dict, Any, List, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class ReviewerAgent:
    """
    AI-powered code reviewer that validates patches before application.
    
    Responsibilities:
    1. Security validation (no dangerous operations)
    2. Multi-tenancy preservation
    3. API contract maintenance
    4. Code quality checks
    5. Risk assessment
    """
    
    def __init__(self):
        # Forbidden patterns that should never be in auto-applied patches
        self.forbidden_patterns = [
            # Database destruction
            (r"DROP\s+TABLE", "CRITICAL: DROP TABLE operation detected"),
            (r"DROP\s+DATABASE", "CRITICAL: DROP DATABASE operation detected"),
            (r"TRUNCATE\s+", "CRITICAL: TRUNCATE operation detected"),
            (r"DELETE\s+FROM\s+\w+\s*;", "WARNING: Unconditional DELETE detected"),
            
            # Schema changes without migration
            (r"ALTER\s+TABLE.*DROP\s+COLUMN", "HIGH: Column deletion detected"),
            (r"ALTER\s+TABLE.*DROP\s+CONSTRAINT", "HIGH: Constraint deletion detected"),
            
            # Authentication bypass attempts
            (r"skip.*auth", "CRITICAL: Authentication skip detected"),
            (r"disable.*security", "CRITICAL: Security disable detected"),
            (r"bypass.*validation", "CRITICAL: Validation bypass detected"),
            
            # Tenant isolation breaches
            (r"tenant_id\s*=\s*None", "CRITICAL: Tenant ID nullification detected"),
            (r"where.*tenant_id\s*!=\s*", "CRITICAL: Cross-tenant query detected"),
            (r"filter.*tenant_id.*or.*True", "CRITICAL: Tenant filter bypass detected"),
            
            # Dangerous file operations
            (r"os\.system\s*\(", "HIGH: OS command execution detected"),
            (r"subprocess\.(call|run|Popen).*shell\s*=\s*True", "HIGH: Shell injection risk"),
            (r"open\s*\([^)]*['\"]\/", "MEDIUM: Absolute path file access"),
            
            # Payment manipulation
            (r"payment.*amount\s*=\s*0", "CRITICAL: Payment zeroing detected"),
            (r"balance\s*=\s*balance", "WARNING: Suspicious balance operation"),
        ]
        
        # Required patterns for certain operations
        self.required_patterns = {
            "database_operation": [
                (r"try:", "Database operations must have error handling"),
                (r"(rollback|commit)", "Database transactions must be properly managed"),
            ],
            "auth_change": [
                (r"JWT|jwt|token", "Auth changes must involve proper token handling"),
            ],
            "tenant_change": [
                (r"tenant_id", "Tenant operations must reference tenant_id"),
            ]
        }
        
        # API endpoint patterns to protect
        self.protected_endpoints = [
            r"@app\.get\s*\(\s*['\"]/admin",
            r"@app\.post\s*\(\s*['\"]/admin",
            r"@app\.put\s*\(\s*['\"]/admin",
            r"@app\.delete\s*\(\s*['\"]/admin",
            r"@app\.get\s*\(\s*['\"]/auth",
            r"@app\.post\s*\(\s*['\"]/auth",
        ]
    
    def review_patch(self, patch_content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Comprehensive review of a patch before application.
        
        Args:
            patch_content: The unified diff patch content
            metadata: Additional context from debugger
            
        Returns:
            Dictionary with approval status and reasoning
        """
        metadata = metadata or {}
        
        review_result = {
            "approved": True,
            "reason": "",
            "risk_level": "low",
            "warnings": [],
            "suggestions": [],
            "blocked_patterns": [],
            "missing_patterns": []
        }
        
        # Step 1: Check for forbidden patterns
        forbidden_found = self._check_forbidden_patterns(patch_content)
        if forbidden_found:
            review_result["approved"] = False
            review_result["reason"] = forbidden_found[0][1]
            review_result["blocked_patterns"] = forbidden_found
            review_result["risk_level"] = "critical"
            
            logger.error(f"❌ Patch blocked: {forbidden_found[0][1]}")
            return review_result
        
        # Step 2: Validate required patterns based on change type
        missing_required = self._check_required_patterns(patch_content, metadata)
        if missing_required:
            review_result["warnings"].extend(missing_required)
            review_result["missing_patterns"] = missing_required
        
        # Step 3: Check for protected endpoint modifications
        protected_changes = self._check_protected_endpoints(patch_content)
        if protected_changes:
            review_result["risk_level"] = "high"
            review_result["warnings"].append(
                "Patch modifies protected endpoints - manual review recommended"
            )
        
        # Step 4: Assess overall risk
        risk_assessment = self._assess_risk(patch_content, metadata)
        review_result["risk_level"] = risk_assessment["level"]
        review_result["risk_factors"] = risk_assessment["factors"]
        
        # Step 5: Check patch size and scope
        scope_assessment = self._assess_scope(patch_content)
        if scope_assessment["too_large"]:
            review_result["warnings"].append(
                f"Patch is too large ({scope_assessment['lines_changed']} lines) - consider breaking into smaller changes"
            )
            if review_result["risk_level"] == "low":
                review_result["risk_level"] = "medium"
        
        # Step 6: Validate multi-tenancy preservation
        tenancy_check = self._validate_tenancy_preservation(patch_content)
        if not tenancy_check["safe"]:
            review_result["approved"] = False
            review_result["reason"] = "Patch may compromise tenant isolation"
            review_result["warnings"].extend(tenancy_check["issues"])
            review_result["risk_level"] = "critical"
            
            logger.error(f"❌ Patch blocked: Tenant isolation risk detected")
            return review_result
        
        # Final decision
        if review_result["approved"]:
            if review_result["risk_level"] == "critical":
                review_result["approved"] = False
                review_result["reason"] = "Critical risk level - manual review required"
            elif review_result["risk_level"] == "high":
                review_result["approved"] = False
                review_result["reason"] = "High risk level - manual review required"
            else:
                review_result["reason"] = "Patch passed all automated checks"
        
        # Log review result
        status = "✅ Approved" if review_result["approved"] else "❌ Rejected"
        logger.info(f"{status} - Risk: {review_result['risk_level']} - {review_result['reason']}")
        
        if review_result["warnings"]:
            for warning in review_result["warnings"]:
                logger.warning(f"⚠️ {warning}")
        
        return review_result
    
    def _check_forbidden_patterns(self, patch_content: str) -> List[Tuple[str, str]]:
        """Check patch for forbidden patterns."""
        found = []
        
        for pattern, message in self.forbidden_patterns:
            if re.search(pattern, patch_content, re.IGNORECASE):
                found.append((pattern, message))
        
        return found
    
    def _check_required_patterns(self, patch_content: str, metadata: Dict[str, Any]) -> List[str]:
        """Check that required patterns are present based on change type."""
        missing = []
        
        fix_type = metadata.get("fix_type", "")
        
        # Determine which required patterns to check
        patterns_to_check = []
        
        if "database" in fix_type or "db" in fix_type:
            patterns_to_check.extend(self.required_patterns.get("database_operation", []))
        
        if "auth" in fix_type or "token" in fix_type:
            patterns_to_check.extend(self.required_patterns.get("auth_change", []))
        
        if "tenant" in fix_type:
            patterns_to_check.extend(self.required_patterns.get("tenant_change", []))
        
        # Check each required pattern
        for pattern, message in patterns_to_check:
            if not re.search(pattern, patch_content, re.IGNORECASE):
                missing.append(message)
        
        return missing
    
    def _check_protected_endpoints(self, patch_content: str) -> List[str]:
        """Check if patch modifies protected endpoints."""
        modified = []
        
        for pattern in self.protected_endpoints:
            if re.search(pattern, patch_content, re.IGNORECASE):
                # Extract endpoint path
                match = re.search(r"['\"](/[^'\"]+)['\"]", patch_content)
                if match:
                    modified.append(match.group(1))
        
        return modified
    
    def _assess_risk(self, patch_content: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Assess overall risk level of the patch."""
        risk_factors = []
        risk_score = 0
        
        # Factor 1: Number of files changed
        files_changed = len(re.findall(r'^--- a/', patch_content, re.MULTILINE))
        if files_changed > 3:
            risk_score += 2
            risk_factors.append(f"Multiple files changed ({files_changed})")
        
        # Factor 2: Lines added/removed
        lines_added = len(re.findall(r'^\+', patch_content, re.MULTILINE))
        lines_removed = len(re.findall(r'^-', patch_content, re.MULTILINE))
        
        if lines_added + lines_removed > 50:
            risk_score += 2
            risk_factors.append(f"Large number of line changes ({lines_added + lines_removed})")
        elif lines_added + lines_removed > 20:
            risk_score += 1
            risk_factors.append(f"Moderate line changes ({lines_added + lines_removed})")
        
        # Factor 3: Sensitive file types
        sensitive_files = ['auth', 'user', 'payment', 'tenant', 'config', 'settings']
        for sensitive in sensitive_files:
            if sensitive in patch_content.lower():
                risk_score += 1
                risk_factors.append(f"Modifies sensitive component ({sensitive})")
        
        # Factor 4: Metadata risk level
        metadata_risk = metadata.get("analysis", {}).get("risk_level", "low")
        if metadata_risk == "high":
            risk_score += 2
            risk_factors.append("Debugger flagged as high risk")
        elif metadata_risk == "medium":
            risk_score += 1
            risk_factors.append("Debugger flagged as medium risk")
        
        # Factor 5: Type of fix
        high_risk_fixes = ['tenant_isolation', 'auth_enhancement', 'database_error_handling']
        if metadata.get("fix_type") in high_risk_fixes:
            risk_score += 1
            risk_factors.append(f"High-risk fix type ({metadata.get('fix_type')})")
        
        # Determine risk level
        if risk_score >= 5:
            level = "critical"
        elif risk_score >= 3:
            level = "high"
        elif risk_score >= 1:
            level = "medium"
        else:
            level = "low"
        
        return {"level": level, "factors": risk_factors, "score": risk_score}
    
    def _assess_scope(self, patch_content: str) -> Dict[str, Any]:
        """Assess the scope and size of the patch."""
        lines_changed = 0
        
        for line in patch_content.split('\n'):
            if line.startswith('+') and not line.startswith('+++'):
                lines_changed += 1
            elif line.startswith('-') and not line.startswith('---'):
                lines_changed += 1
        
        return {
            "too_large": lines_changed > 100,
            "lines_changed": lines_changed,
            "recommendation": "Keep patches under 100 lines for safety" if lines_changed > 100 else ""
        }
    
    def _validate_tenancy_preservation(self, patch_content: str) -> Dict[str, Any]:
        """Validate that patch doesn't compromise tenant isolation."""
        issues = []
        
        # Check for removal of tenant_id filters
        if re.search(r'^-.*tenant_id', patch_content, re.MULTILINE):
            if not re.search(r'^\+.*tenant_id', patch_content, re.MULTILINE):
                issues.append("Removing tenant_id filtering without replacement")
        
        # Check for adding OR conditions that might bypass tenant filters
        if re.search(r'\|\|.*True|or.*True', patch_content):
            issues.append("Adding OR TRUE condition may bypass tenant filters")
        
        # Check for removing tenant validation
        if re.search(r'^-.*tenant.*valid|^-\s*if.*tenant', patch_content, re.MULTILINE):
            issues.append("Removing tenant validation logic")
        
        # Check for hardcoded tenant IDs
        if re.search(r'tenant_id\s*=\s*["\'][a-f0-9-]+["\']', patch_content):
            issues.append("Hardcoded tenant ID detected")
        
        return {
            "safe": len(issues) == 0,
            "issues": issues
        }


def review_patch(patch_content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Main entry point for the reviewer agent.
    
    Args:
        patch_content: The unified diff patch content
        metadata: Additional context from debugger
        
    Returns:
        Dictionary with approval status and reasoning
    """
    logger.info("🔍 Reviewer agent analyzing patch...")
    
    reviewer = ReviewerAgent()
    result = reviewer.review_patch(patch_content, metadata)
    
    return result


# For direct invocation
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Read patch from file
        with open(sys.argv[1], 'r') as f:
            patch_content = f.read()
        
        metadata = {}
        if len(sys.argv) > 2:
            import json
            metadata = json.loads(sys.argv[2])
        
        result = review_patch(patch_content, metadata)
        
        print("\n" + "="*60)
        print("REVIEW RESULTS")
        print("="*60)
        print(f"Approved: {result['approved']}")
        print(f"Risk Level: {result['risk_level']}")
        print(f"Reason: {result['reason']}")
        
        if result['warnings']:
            print("\nWarnings:")
            for warning in result['warnings']:
                print(f"  ⚠️ {warning}")
        
        if result['blocked_patterns']:
            print("\nBlocked Patterns:")
            for pattern, message in result['blocked_patterns']:
                print(f"  ❌ {message}")
        
        sys.exit(0 if result['approved'] else 1)
    else:
        print("Usage: python reviewer.py <patch_file> [metadata_json]")
