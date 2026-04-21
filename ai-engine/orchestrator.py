"""
Self-Healing Orchestrator for RestoFlow SaaS Platform

This module coordinates the automated debugging, testing, and patching cycle.
It runs tests, analyzes failures, generates patches, validates them, and applies fixes.
"""

import subprocess
import logging
import os
import sys
from datetime import datetime
from typing import Tuple, Optional, Dict, Any
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai-engine/logs/orchestrator.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Import agents
from agents.debugger import debug_fix
from agents.reviewer import review_patch
from agents.tester import run_tests, get_test_coverage


class SelfHealingOrchestrator:
    """
    Main orchestrator for the self-healing development loop.
    
    Responsibilities:
    1. Run test suite
    2. Analyze failures
    3. Generate patches via AI debugger
    4. Validate patches via AI reviewer
    5. Apply safe patches
    6. Verify fixes
    7. Deploy if successful
    """
    
    def __init__(self, max_retries: int = 5, workspace_dir: str = "/workspace"):
        self.max_retries = max_retries
        self.workspace_dir = Path(workspace_dir)
        self.backend_dir = self.workspace_dir / "backend"
        self.patch_dir = self.workspace_dir / "ai-engine" / "patches"
        self.logs_dir = self.workspace_dir / "ai-engine" / "logs"
        
        # Ensure directories exist
        self.patch_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Patch history for rollback
        self.applied_patches = []
        
    def run_tests(self) -> Tuple[bool, str]:
        """
        Execute the test suite and return success status and output.
        
        Returns:
            Tuple of (success: bool, output: str)
        """
        logger.info("Running test suite...")
        
        try:
            result = subprocess.run(
                ["pytest", "-v", "--tb=short", "--maxfail=3"],
                cwd=self.backend_dir,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            output = result.stdout + result.stderr
            success = result.returncode == 0
            
            # Log test results
            if success:
                logger.info("✅ All tests passed!")
            else:
                logger.error(f"❌ Tests failed with exit code {result.returncode}")
                
            return success, output
            
        except subprocess.TimeoutExpired:
            logger.error("Test execution timed out after 5 minutes")
            return False, "TIMEOUT: Test execution exceeded 5 minutes"
        except Exception as e:
            logger.error(f"Error running tests: {str(e)}")
            return False, f"ERROR: {str(e)}"
    
    def apply_patch(self, patch_content: str, patch_name: str) -> bool:
        """
        Apply a unified diff patch to the codebase.
        
        Args:
            patch_content: The patch content in unified diff format
            patch_name: Name for the patch file
            
        Returns:
            True if patch applied successfully, False otherwise
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        patch_filename = f"{timestamp}_{patch_name}.patch"
        patch_path = self.patch_dir / patch_filename
        
        try:
            # Write patch to file
            with open(patch_path, 'w') as f:
                f.write(patch_content)
            
            logger.info(f"Applying patch: {patch_filename}")
            
            # Apply patch using git
            result = subprocess.run(
                ["git", "apply", "--check", str(patch_path)],
                cwd=self.workspace_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                logger.error(f"Patch validation failed: {result.stderr}")
                return False
            
            # Actually apply the patch
            result = subprocess.run(
                ["git", "apply", str(patch_path)],
                cwd=self.workspace_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                self.applied_patches.append(patch_path)
                logger.info(f"✅ Patch applied successfully: {patch_filename}")
                return True
            else:
                logger.error(f"Failed to apply patch: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error applying patch: {str(e)}")
            return False
    
    def rollback_last_patch(self) -> bool:
        """
        Rollback the last applied patch.
        
        Returns:
            True if rollback successful, False otherwise
        """
        if not self.applied_patches:
            logger.warning("No patches to rollback")
            return False
        
        last_patch = self.applied_patches.pop()
        
        try:
            logger.info(f"Rolling back patch: {last_patch.name}")
            
            result = subprocess.run(
                ["git", "apply", "-R", str(last_patch)],
                cwd=self.workspace_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("✅ Rollback successful")
                return True
            else:
                logger.error(f"Rollback failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error during rollback: {str(e)}")
            return False
    
    def deploy_if_successful(self) -> bool:
        """
        Deploy the application using Docker if all tests pass.
        
        Returns:
            True if deployment successful, False otherwise
        """
        logger.info("Deploying application...")
        
        try:
            result = subprocess.run(
                ["docker-compose", "up", "-d", "--build"],
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout for build
            )
            
            if result.returncode == 0:
                logger.info("✅ Deployment successful!")
                return True
            else:
                logger.error(f"Deployment failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error during deployment: {str(e)}")
            return False
    
    def run_healing_cycle(self) -> Dict[str, Any]:
        """
        Execute one complete self-healing cycle.
        
        Returns:
            Dictionary with cycle results
        """
        cycle_result = {
            "success": False,
            "attempts": 0,
            "patches_applied": 0,
            "errors": [],
            "final_status": ""
        }
        
        for attempt in range(1, self.max_retries + 1):
            cycle_result["attempts"] = attempt
            logger.info(f"\n{'='*50}")
            logger.info(f"Healing Cycle Attempt {attempt}/{self.max_retries}")
            logger.info(f"{'='*50}\n")
            
            # Step 1: Run tests
            success, test_output = self.run_tests()
            
            if success:
                cycle_result["success"] = True
                cycle_result["final_status"] = "All tests passed - ready to deploy"
                logger.info("✅ Tests Passed - Proceeding to deployment")
                
                # Deploy
                if self.deploy_if_successful():
                    cycle_result["final_status"] = "Tests passed and deployment successful"
                    break
                else:
                    cycle_result["errors"].append("Deployment failed despite passing tests")
                    break
            
            # Step 2: Analyze failures and generate patch
            logger.info("❌ Tests Failed - Initiating debug cycle...")
            
            try:
                # Call debugger agent
                patch_result = debug_fix(test_output)
                
                if not patch_result.get("patch"):
                    logger.error("Debugger failed to generate a patch")
                    cycle_result["errors"].append("No patch generated by debugger")
                    continue
                
                # Step 3: Review patch
                logger.info("Reviewing generated patch...")
                review_result = review_patch(patch_result["patch"], patch_result.get("metadata", {}))
                
                if not review_result["approved"]:
                    logger.warning(f"⚠️ Patch rejected by reviewer: {review_result['reason']}")
                    cycle_result["errors"].append(f"Patch rejected: {review_result['reason']}")
                    continue
                
                # Step 4: Apply patch
                patch_name = f"fix_attempt_{attempt}"
                if not self.apply_patch(patch_result["patch"], patch_name):
                    logger.error("Failed to apply patch")
                    cycle_result["errors"].append("Patch application failed")
                    continue
                
                cycle_result["patches_applied"] += 1
                logger.info("✅ Patch applied - Re-running tests...")
                
            except Exception as e:
                error_msg = f"Error in healing cycle: {str(e)}"
                logger.error(error_msg)
                cycle_result["errors"].append(error_msg)
                continue
        
        if not cycle_result["success"]:
            cycle_result["final_status"] = "Max retries reached - manual intervention required"
            logger.error(f"\n{'!'*50}")
            logger.error("SELF-HEALING FAILED - MANUAL INTERVENTION REQUIRED")
            logger.error(f"{'!'*50}\n")
        
        return cycle_result


def main():
    """Main entry point for the self-healing orchestrator."""
    logger.info("🚀 Starting RestoFlow Self-Healing Orchestrator")
    logger.info(f"Workspace: /workspace")
    logger.info(f"Max retries: 5")
    
    orchestrator = SelfHealingOrchestrator(max_retries=5)
    
    try:
        result = orchestrator.run_healing_cycle()
        
        # Log final results
        logger.info("\n" + "="*60)
        logger.info("FINAL RESULTS")
        logger.info("="*60)
        logger.info(f"Success: {result['success']}")
        logger.info(f"Attempts: {result['attempts']}")
        logger.info(f"Patches Applied: {result['patches_applied']}")
        logger.info(f"Status: {result['final_status']}")
        
        if result['errors']:
            logger.error("Errors encountered:")
            for error in result['errors']:
                logger.error(f"  - {error}")
        
        # Exit with appropriate code
        sys.exit(0 if result['success'] else 1)
        
    except KeyboardInterrupt:
        logger.info("Orchestrator interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Fatal error in orchestrator: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
