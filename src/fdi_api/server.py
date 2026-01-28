#!/usr/bin/env python3
"""Foreman Discovery Image Reboot API Server.

This API provides an endpoint for Foreman to trigger system reboot.
Compatible with Foreman Discovery plugin's BMC API expectations.
"""

import os
import subprocess
import logging
from flask import Flask, jsonify, request

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)

    @app.route("/reboot", methods=["PUT", "POST"])
    def reboot():
        """
        Trigger system reboot.

        Returns:
            JSON response indicating success or failure.
        """
        logger.info("Reboot requested from %s", request.remote_addr)

        try:
            # Use systemctl to initiate reboot
            # This is safer than direct reboot command as it allows
            # systemd to properly shut down services
            subprocess.Popen(
                ["systemctl", "reboot"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            return jsonify({
                "status": "success",
                "message": "Reboot initiated"
            }), 200

        except Exception as e:
            logger.error("Failed to initiate reboot: %s", e)
            return jsonify({
                "status": "error",
                "message": str(e)
            }), 500

    @app.route("/bmc/<hostname>/chassis/power/cycle", methods=["PUT"])
    def bmc_power_cycle(hostname: str):
        """
        BMC-compatible power cycle endpoint.

        This endpoint mimics the Foreman Proxy BMC API for compatibility
        with the Foreman Discovery plugin.

        Args:
            hostname: Ignored, but required for API compatibility.

        Returns:
            JSON response indicating success or failure.
        """
        logger.info("BMC power cycle requested for %s from %s",
                    hostname, request.remote_addr)

        try:
            subprocess.Popen(
                ["systemctl", "reboot"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            return jsonify({
                "action": "power",
                "result": True
            }), 200

        except Exception as e:
            logger.error("Failed to initiate power cycle: %s", e)
            return jsonify({
                "action": "power",
                "result": False,
                "message": str(e)
            }), 500

    @app.route("/health", methods=["GET"])
    def health():
        """
        Health check endpoint.

        Returns:
            JSON response indicating service is healthy.
        """
        return jsonify({
            "status": "healthy",
            "service": "fdi-api"
        }), 200

    @app.route("/version", methods=["GET"])
    def version():
        """
        Version endpoint.

        Returns:
            JSON response with version information.
        """
        return jsonify({
            "version": "1.0.0",
            "service": "fdi-api"
        }), 200

    return app


def main() -> None:
    """Main entry point for development server."""
    port = int(os.environ.get("FDI_API_PORT", "8080"))
    host = os.environ.get("FDI_API_HOST", "0.0.0.0")

    app = create_app()
    logger.info("Starting FDI API server on %s:%d", host, port)
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()
