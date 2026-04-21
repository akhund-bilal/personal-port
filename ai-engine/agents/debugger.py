"""
Debugger Agent for RestoFlow Self-Healing System

Analyzes test failures and generates minimal, targeted patches.
Designed specifically for FastAPI multi-tenant SaaS architecture.
"""

import logging
import re
from typing import Dict, Any, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)


class DebuggerAgent:
    """
    AI-powered debugger agent that analyzes test failures and generates fixes.
    
    Specialized for:
    - FastAPI applications
    - Multi-tenant architectures
    - PostgreSQL database operations
    - JWT authentication flows
    - Order management workflows
    """
    
    def __init__(self):
        self.workspace_dir = Path("/workspace")
        self.backend_dir = self.workspace_dir / "backend"
        
        # Common error patterns and their fixes
        self.error_patterns = {
            "ImportError": self._fix_import_error,
            "ModuleNotFoundError": self._fix_import_error,
            "KeyError": self._fix_key_error,
            "AttributeError": self._fix_attribute_error,
            "ValidationError": self._fix_validation_error,
            "IntegrityError": self._fix_database_error,
            "AuthenticationError": self._fix_auth_error,
            "TenantIsolationError": self._fix_tenant_error,
        }
    
    def analyze_failure(self, test_output: str) -> Dict[str, Any]:
        """
        Analyze test failure output to identify root cause.
        
        Args:
            test_output: Combined stdout/stderr from test run
            
        Returns:
            Dictionary with analysis results
        """
        analysis = {
            "error_type": None,
            "error_message": None,
            "file_path": None,
            "line_number": None,
            "root_cause": None,
            "suggested_fix": None,
            "risk_level": "low",
            "affected_components": []
        }
        
        # Parse common error patterns
        lines = test_output.split('\n')
        
        for i, line in enumerate(lines):
            # Look for Python traceback patterns
            if 'ERROR' in line or 'FAILED' in line or 'Traceback' in line:
                # Extract error type
                error_match = re.search(r'(\w+Error):\s*(.+)', line)
                if error_match:
                    analysis["error_type"] = error_match.group(1)
                    analysis["error_message"] = error_match.group(2).strip()
                
                # Look for file path and line number
                if i + 1 < len(lines):
                    file_match = re.search(r'File "([^"]+)", line (\d+)', lines[i + 1])
                    if file_match:
                        analysis["file_path"] = file_match.group(1)
                        analysis["line_number"] = int(file_match.group(2))
                
                break
        
        # Determine root cause based on error type
        if analysis["error_type"]:
            analysis["root_cause"] = self._determine_root_cause(
                analysis["error_type"],
                analysis["error_message"]
            )
            
            # Assess risk level
            analysis["risk_level"] = self._assess_risk(analysis)
            
            # Identify affected components
            analysis["affected_components"] = self._identify_affected_components(
                analysis["file_path"]
            )
        
        return analysis
    
    def _determine_root_cause(self, error_type: str, error_message: str) -> str:
        """Determine the root cause based on error type and message."""
        
        root_causes = {
            "ImportError": lambda msg: "Missing or incorrect import statement",
            "ModuleNotFoundError": lambda msg: f"Module not found: {msg.split("'")[1] if "'" in msg else 'unknown'}",
            "KeyError": lambda msg: f"Accessing non-existent dictionary key: {msg}",
            "AttributeError": lambda msg: f"Accessing non-existent attribute: {msg}",
            "ValidationError": lambda msg: "Data validation failed - check schema constraints",
            "IntegrityError": lambda msg: "Database constraint violation - check foreign keys or unique constraints",
            "AuthenticationError": lambda msg: "JWT token invalid or expired - check authentication flow",
            "TenantIsolationError": lambda msg: "Tenant ID missing or incorrect - multi-tenancy breach",
        }
        
        return root_causes.get(error_type, lambda msg: "Unknown error - manual investigation required")(error_message)
    
    def _assess_risk(self, analysis: Dict[str, Any]) -> str:
        """Assess the risk level of the proposed fix."""
        
        high_risk_indicators = [
            "DROP", "DELETE", "TRUNCATE",
            "tenant_id", "authentication",
            "payment", "transaction"
        ]
        
        medium_risk_indicators = [
            "UPDATE", "INSERT",
            "database", "schema"
        ]
        
        error_msg = (analysis.get("error_message") or "").upper()
        root_cause = (analysis.get("root_cause") or "").lower()
        
        if any(indicator in error_msg or indicator in root_cause for indicator in high_risk_indicators):
            return "high"
        elif any(indicator in error_msg or indicator in root_cause for indicator in medium_risk_indicators):
            return "medium"
        else:
            return "low"
    
    def _identify_affected_components(self, file_path: Optional[str]) -> List[str]:
        """Identify which system components are affected by the error."""
        
        if not file_path:
            return []
        
        components = []
        
        if "auth" in file_path or "user" in file_path:
            components.append("User/Auth Service")
        if "order" in file_path:
            components.append("Order Management")
        if "menu" in file_path:
            components.append("Menu Management")
        if "kitchen" in file_path:
            components.append("Kitchen Workflow")
        if "delivery" in file_path or "rider" in file_path:
            components.append("Delivery Assignment")
        if "notification" in file_path:
            components.append("Notification Service")
        if "tenant" in file_path:
            components.append("Multi-tenancy Layer")
        
        return components
    
    def generate_patch(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """
        Generate a unified diff patch to fix the identified issue.
        
        Args:
            analysis: Error analysis results
            test_output: Full test output for context
            
        Returns:
            Dictionary with patch content and metadata, or None if unable to generate
        """
        
        if not analysis.get("file_path"):
            logger.warning("Cannot generate patch without file path")
            return None
        
        error_type = analysis.get("error_type")
        
        # Dispatch to specific fix generator
        fix_generator = self.error_patterns.get(error_type)
        
        if fix_generator:
            return fix_generator(analysis, test_output)
        else:
            # Generic fix attempt
            return self._generate_generic_patch(analysis, test_output)
    
    def _fix_import_error(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate patch for import errors."""
        
        error_msg = analysis.get("error_message", "")
        file_path = analysis.get("file_path", "")
        
        # Extract missing module name
        module_match = re.search(r"(?:cannot import|No module) ['\"]?([^'\"]+)['\"]?", error_msg)
        if not module_match:
            return None
        
        missing_module = module_match.group(1)
        
        # Generate patch to add import
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -1,3 +1,4 @@
+import {missing_module}
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "import_addition",
                "missing_module": missing_module,
                "description": f"Added missing import for {missing_module}"
            }
        }
    
    def _fix_key_error(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate patch for KeyError issues."""
        
        error_msg = analysis.get("error_message", "")
        file_path = analysis.get("file_path", "")
        line_number = analysis.get("line_number")
        
        # Extract missing key
        key_match = re.search(r"KeyError: ['\"]?([^'\"]+)['\"]?", error_msg)
        if not key_match:
            return None
        
        missing_key = key_match.group(1)
        
        # Suggest using .get() method with default
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -{line_number-2},{5} +{line_number-2},{5}
-    value = data['{missing_key}']
+    value = data.get('{missing_key}', None)
+    if value is None:
+        raise ValueError(f"Required field '{missing_key}' is missing")
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "safe_dict_access",
                "missing_key": missing_key,
                "description": f"Added safe access for key '{missing_key}' with validation"
            }
        }
    
    def _fix_attribute_error(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate patch for AttributeError issues."""
        
        error_msg = analysis.get("error_message", "")
        file_path = analysis.get("file_path", "")
        
        # Extract object and attribute
        attr_match = re.search(r"'(\w+)' object has no attribute '(\w+)'", error_msg)
        if not attr_match:
            return None
        
        obj_type = attr_match.group(1)
        missing_attr = attr_match.group(2)
        
        # Suggest adding attribute check or initialization
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -1,3 +1,6 @@
+# Ensure {obj_type} has attribute {missing_attr}
+if not hasattr(obj, '{missing_attr}'):
+    obj.{missing_attr} = None
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "attribute_initialization",
                "object_type": obj_type,
                "missing_attribute": missing_attr,
                "description": f"Added initialization for missing attribute '{missing_attr}'"
            }
        }
    
    def _fix_validation_error(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate patch for Pydantic/validation errors."""
        
        file_path = analysis.get("file_path", "")
        
        # Generic validation fix - add better error handling
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -1,3 +1,7 @@
+from pydantic import ValidationError
+
+# Enhanced validation error handling
+try:
     # Validation logic here
-except ValidationError as e:
-    raise HTTPException(status_code=400, detail=f"Validation failed: {str(e)}")
+except ValidationError as e:
+    logger.error(f"Validation error: {e}")
+    raise HTTPException(status_code=400, detail={"errors": e.errors()})
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "validation_enhancement",
                "description": "Enhanced validation error handling with detailed error messages"
            }
        }
    
    def _fix_database_error(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate patch for database integrity errors."""
        
        file_path = analysis.get("file_path", "")
        error_msg = analysis.get("error_message", "")
        
        # Check for tenant isolation issues
        if "tenant" in error_msg.lower():
            return self._fix_tenant_error(analysis, test_output)
        
        # Generic database error fix
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -1,3 +1,8 @@
+from sqlalchemy.exc import IntegrityError
+
+# Enhanced database error handling
+try:
     # Database operation
-except IntegrityError as e:
-    db.rollback()
-    raise HTTPException(status_code=400, detail="Database constraint violation")
+except IntegrityError as e:
+    db.rollback()
+    logger.error(f"Database integrity error: {e}")
+    raise HTTPException(status_code=400, detail=f"Constraint violation: {str(e.orig)}")
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "database_error_handling",
                "description": "Added proper rollback and error handling for database integrity errors"
            }
        }
    
    def _fix_auth_error(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate patch for authentication errors."""
        
        file_path = analysis.get("file_path", "")
        
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -1,3 +1,9 @@
+from fastapi import HTTPException, status
+from jose import JWTError, jwt
+
+# Enhanced JWT validation
+def validate_token(token: str):
+    try:
+        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
+        return payload
+    except JWTError as e:
+        raise HTTPException(
+            status_code=status.HTTP_401_UNAUTHORIZED,
+            detail="Invalid or expired token",
+            headers={"WWW-Authenticate": "Bearer"},
+        )
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "auth_enhancement",
                "description": "Enhanced JWT token validation with proper error handling"
            }
        }
    
    def _fix_tenant_error(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate patch for tenant isolation errors."""
        
        file_path = analysis.get("file_path", "")
        
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -1,3 +1,12 @@
+# CRITICAL: Tenant isolation enforcement
+def enforce_tenant_isolation(query, tenant_id: str):
+    \"\"\"
+    Ensure all database queries are scoped to the correct tenant.
+    This prevents cross-tenant data leakage.
+    \"\"\"
+    if not tenant_id:
+        raise HTTPException(status_code=403, detail="Tenant ID required")
+    
+    return query.filter_by(tenant_id=tenant_id)
+
+# Usage example:
+# orders = enforce_tenant_isolation(db.query(Order), current_tenant.id).all()
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "tenant_isolation",
                "severity": "critical",
                "description": "Added tenant isolation enforcement to prevent cross-tenant data access"
            }
        }
    
    def _generate_generic_patch(self, analysis: Dict[str, Any], test_output: str) -> Optional[Dict[str, Any]]:
        """Generate a generic patch when specific fix is not available."""
        
        file_path = analysis.get("file_path", "")
        error_type = analysis.get("error_type", "Unknown")
        
        # Generic error handling enhancement
        patch_content = f"""--- a/{file_path}
+++ b/{file_path}
@@ -1,3 +1,8 @@
+import logging
+
+logger = logging.getLogger(__name__)
+
+# Enhanced error handling for {error_type}
+try:
     # Original code
-except Exception as e:
-    logger.error(f"Error in {file_path}: {{str(e)}}")
-    raise
 
 """
        
        return {
            "patch": patch_content,
            "metadata": {
                "fix_type": "generic_error_handling",
                "description": f"Added generic error handling for {error_type}"
            }
        }


def debug_fix(test_output: str) -> Dict[str, Any]:
    """
    Main entry point for the debugger agent.
    
    Args:
        test_output: Combined output from failed test run
        
    Returns:
        Dictionary with patch and metadata
    """
    logger.info("🔍 Debugger agent analyzing test failures...")
    
    debugger = DebuggerAgent()
    
    # Step 1: Analyze the failure
    analysis = debugger.analyze_failure(test_output)
    
    if not analysis.get("error_type"):
        logger.warning("Could not identify error type from test output")
        return {"patch": None, "metadata": {"error": "Failed to analyze test output"}}
    
    logger.info(f"Identified error: {analysis['error_type']}")
    logger.info(f"Root cause: {analysis['root_cause']}")
    logger.info(f"Risk level: {analysis['risk_level']}")
    
    # Step 2: Generate patch
    patch_result = debugger.generate_patch(analysis, test_output)
    
    if patch_result:
        logger.info("✅ Patch generated successfully")
        patch_result["metadata"]["analysis"] = analysis
        return patch_result
    else:
        logger.error("❌ Failed to generate patch")
        return {"patch": None, "metadata": {"error": "Failed to generate patch", "analysis": analysis}}


# For direct invocation
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Read test output from file
        with open(sys.argv[1], 'r') as f:
            test_output = f.read()
        
        result = debug_fix(test_output)
        
        if result.get("patch"):
            print("Generated Patch:")
            print(result["patch"])
            print("\nMetadata:")
            print(result["metadata"])
        else:
            print("Failed to generate patch")
            print(result)
    else:
        print("Usage: python debugger.py <test_output_file>")
