"""
Production Error Hook for Runtime Self-Healing

Captures production errors and sends them to the AI debugger
for automatic analysis and potential fixes.
"""

import asyncio
import logging
import traceback
from typing import Optional, Dict, Any, Callable
from datetime import datetime
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class ProductionErrorHook:
    """
    Captures production errors and triggers AI debugging.
    
    Features:
    - Automatic error capture
    - Context enrichment
    - Deduplication
    - Priority-based handling
    - Integration with fix memory
    """
    
    def __init__(
        self,
        log_file: str = "logs/production_errors.log",
        ai_debugger_callback: Optional[Callable] = None,
        max_errors_per_hour: int = 10
    ):
        self.log_file = Path(log_file)
        self.ai_debugger_callback = ai_debugger_callback
        self.max_errors_per_hour = max_errors_per_hour
        self.error_counts: Dict[str, int] = {}
        self.last_reset: datetime = datetime.utcnow()
        
        # Ensure log directory exists
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Setup dedicated error logger
        self.error_logger = logging.getLogger('production_errors')
        self.error_logger.setLevel(logging.ERROR)
        
        handler = logging.FileHandler(self.log_file)
        handler.setFormatter(
            logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        )
        self.error_logger.addHandler(handler)
    
    def _should_process_error(self, error_signature: str) -> bool:
        """
        Rate limiting to prevent error storms.
        Returns True if error should be processed.
        """
        now = datetime.utcnow()
        
        # Reset counts every hour
        if (now - self.last_reset).total_seconds() > 3600:
            self.error_counts.clear()
            self.last_reset = now
        
        count = self.error_counts.get(error_signature, 0)
        if count >= self.max_errors_per_hour:
            logger.warning(f"Error {error_signature} exceeded rate limit")
            return False
        
        self.error_counts[error_signature] = count + 1
        return True
    
    def _generate_signature(self, exc_type: str, traceback_str: str) -> str:
        """Generate a signature for error deduplication."""
        import hashlib
        # Use exception type and first few lines of traceback
        tb_lines = traceback_str.split('\n')[:5]
        tb_summary = '\n'.join(tb_lines)
        content = f"{exc_type}:{tb_summary}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def capture_error(
        self,
        exception: Exception,
        context: Optional[Dict[str, Any]] = None,
        severity: str = 'high'
    ):
        """
        Capture a production error for analysis.
        
        Args:
            exception: The exception that occurred
            context: Additional context (user_id, endpoint, etc.)
            severity: low/medium/high/critical
        """
        exc_type = type(exception).__name__
        traceback_str = traceback.format_exc()
        signature = self._generate_signature(exc_type, traceback_str)
        
        # Check rate limit
        if not self._should_process_error(signature):
            return
        
        # Enrich error data
        error_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "exception_type": exc_type,
            "exception_message": str(exception),
            "traceback": traceback_str,
            "signature": signature,
            "severity": severity,
            "context": context or {},
            "python_version": f"{__import__('sys').version_info.major}.{__import__('sys').version_info.minor}",
            "platform": __import__('platform').platform()
        }
        
        # Log error
        self.error_logger.error(
            f"[{severity.upper()}] {exc_type}: {exception}\n"
            f"Signature: {signature}\n"
            f"Context: {json.dumps(context, default=str) if context else 'None'}"
        )
        
        # Store detailed error JSON
        error_file = self.log_file.parent / f"errors/{signature}.json"
        error_file.parent.mkdir(parents=True, exist_ok=True)
        with open(error_file, 'w') as f:
            json.dump(error_data, f, indent=2, default=str)
        
        # Trigger AI debugger if callback is set
        if self.ai_debugger_callback:
            try:
                logger.info(f"Sending error {signature} to AI debugger")
                if asyncio.iscoroutinefunction(self.ai_debugger_callback):
                    asyncio.create_task(self.ai_debugger_callback(error_data))
                else:
                    self.ai_debugger_callback(error_data)
            except Exception as e:
                logger.error(f"Failed to send error to AI debugger: {e}")
        
        return signature
    
    def decorate_handler(self, func: Callable):
        """
        Decorator to automatically capture errors in a function.
        
        Usage:
            @error_hook.decorate_handler
            async def process_order(...):
                ...
        """
        import functools
        
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                context = {
                    "function": func.__name__,
                    "args": str(args)[:200],
                    "kwargs": str(kwargs)[:200]
                }
                self.capture_error(e, context=context, severity='high')
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                context = {
                    "function": func.__name__,
                    "args": str(args)[:200],
                    "kwargs": str(kwargs)[:200]
                }
                self.capture_error(e, context=context, severity='high')
                raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get statistics about captured errors."""
        error_dir = self.log_file.parent / "errors"
        
        if not error_dir.exists():
            return {"total_errors": 0}
        
        error_files = list(error_dir.glob("*.json"))
        
        # Count by severity
        severity_counts = {}
        exception_counts = {}
        
        for error_file in error_files:
            try:
                with open(error_file, 'r') as f:
                    data = json.load(f)
                    severity = data.get('severity', 'unknown')
                    exc_type = data.get('exception_type', 'Unknown')
                    
                    severity_counts[severity] = severity_counts.get(severity, 0) + 1
                    exception_counts[exc_type] = exception_counts.get(exc_type, 0) + 1
            except:
                continue
        
        return {
            "total_errors": len(error_files),
            "by_severity": severity_counts,
            "by_exception": exception_counts,
            "rate_limit": self.max_errors_per_hour,
            "log_file": str(self.log_file)
        }


# Global instance
_error_hook: Optional[ProductionErrorHook] = None


def init_error_hook(
    log_file: str = "logs/production_errors.log",
    ai_debugger_callback: Optional[Callable] = None
) -> ProductionErrorHook:
    """Initialize the production error hook."""
    global _error_hook
    _error_hook = ProductionErrorHook(log_file, ai_debugger_callback)
    logger.info("Production error hook initialized")
    return _error_hook


def get_error_hook() -> ProductionErrorHook:
    """Get the error hook instance."""
    if _error_hook is None:
        raise RuntimeError("Error hook not initialized. Call init_error_hook first.")
    return _error_hook


def capture_production_error(
    exception: Exception,
    context: Optional[Dict[str, Any]] = None,
    severity: str = 'high'
) -> Optional[str]:
    """Convenience function to capture an error."""
    return get_error_hook().capture_error(exception, context, severity)


# FastAPI exception handler integration
async def fastapi_exception_handler(request, exc: Exception):
    """
    FastAPI exception handler that captures errors.
    
    Add to your app:
        from app.core.production_error_hook import fastapi_exception_handler
        app.add_exception_handler(Exception, fastapi_exception_handler)
    """
    error_hook = get_error_hook()
    
    context = {
        "endpoint": request.url.path,
        "method": request.method,
        "client_ip": request.client.host if request.client else "unknown",
        "headers": dict(request.headers)
    }
    
    signature = error_hook.capture_error(exc, context=context, severity='high')
    
    # Return generic error response (don't leak details)
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "reference_id": signature  # For support team lookup
        }
    )
