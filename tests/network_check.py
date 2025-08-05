#!/usr/bin/env python3
"""
Network connectivity checker for troubleshooting Telegram bot connection issues
"""

import asyncio
import aiohttp
import socket
import sys
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def check_dns_resolution(hostname: str) -> bool:
    """Check if DNS resolution works for a hostname"""
    try:
        socket.gethostbyname(hostname)
        logger.info(f"✅ DNS resolution for {hostname}: SUCCESS")
        return True
    except socket.gaierror as e:
        logger.error(f"❌ DNS resolution for {hostname}: FAILED - {e}")
        return False


async def check_http_connectivity(url: str, timeout: int = 10) -> bool:
    """Check HTTP/HTTPS connectivity to a URL"""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
            async with session.get(url) as response:
                if response.status == 200:
                    logger.info(f"✅ HTTP connectivity to {url}: SUCCESS (Status: {response.status})")
                    return True
                else:
                    logger.warning(f"⚠️ HTTP connectivity to {url}: PARTIAL (Status: {response.status})")
                    return False
    except asyncio.TimeoutError:
        logger.error(f"❌ HTTP connectivity to {url}: TIMEOUT after {timeout}s")
        return False
    except Exception as e:
        logger.error(f"❌ HTTP connectivity to {url}: FAILED - {e}")
        return False


async def check_telegram_api(bot_token: str = None) -> bool:
    """Check connectivity to Telegram Bot API"""
    base_url = "https://api.telegram.org"
    
    # Check basic connectivity first
    if not await check_http_connectivity(base_url):
        return False
    
    # If token is provided, check bot-specific endpoint
    if bot_token:
        bot_url = f"{base_url}/bot{bot_token}/getMe"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(bot_url) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('ok'):
                            bot_info = data.get('result', {})
                            logger.info(f"✅ Bot API connectivity: SUCCESS")
                            logger.info(f"   Bot username: @{bot_info.get('username', 'unknown')}")
                            logger.info(f"   Bot name: {bot_info.get('first_name', 'unknown')}")
                            return True
                        else:
                            logger.error(f"❌ Bot API returned error: {data}")
                            return False
                    else:
                        logger.error(f"❌ Bot API HTTP error: {response.status}")
                        return False
        except Exception as e:
            logger.error(f"❌ Bot API connectivity: FAILED - {e}")
            return False
    
    return True


async def check_proxy_settings():
    """Check if proxy settings might be interfering"""
    import os
    
    proxy_vars = ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']
    proxy_found = False
    
    for var in proxy_vars:
        value = os.environ.get(var)
        if value:
            logger.info(f"🔍 Proxy setting found: {var}={value}")
            proxy_found = True
    
    if not proxy_found:
        logger.info("✅ No proxy settings detected")
    
    return proxy_found


async def run_comprehensive_check(bot_token: str = None):
    """Run comprehensive network connectivity check"""
    logger.info("🔍 Starting comprehensive network connectivity check...")
    logger.info("=" * 60)
    
    # Check basic connectivity
    logger.info("1️⃣ Checking basic connectivity...")
    dns_ok = await check_dns_resolution("api.telegram.org")
    google_ok = await check_dns_resolution("google.com")
    
    if not (dns_ok and google_ok):
        logger.error("❌ Basic DNS resolution failed. Check your internet connection.")
        return False
    
    # Check HTTP connectivity
    logger.info("\n2️⃣ Checking HTTP connectivity...")
    telegram_http_ok = await check_http_connectivity("https://api.telegram.org")
    google_http_ok = await check_http_connectivity("https://www.google.com")
    
    if not telegram_http_ok:
        logger.error("❌ Cannot reach Telegram API. This might be a firewall or network issue.")
        if google_http_ok:
            logger.info("   Google is reachable, so Telegram might be blocked in your network.")
    
    # Check Telegram Bot API
    logger.info("\n3️⃣ Checking Telegram Bot API...")
    if bot_token:
        bot_api_ok = await check_telegram_api(bot_token)
    else:
        logger.warning("⚠️ No bot token provided. Skipping bot-specific API check.")
        logger.info("   To check your bot token, run: python network_check.py YOUR_BOT_TOKEN")
        bot_api_ok = await check_telegram_api()
    
    # Check proxy settings
    logger.info("\n4️⃣ Checking proxy settings...")
    await check_proxy_settings()
    
    # Check Windows-specific network issues
    if sys.platform == "win32":
        logger.info("\n5️⃣ Windows-specific checks...")
        logger.info("   ℹ️ If you're on Windows with strict firewall/antivirus:")
        logger.info("     - Check Windows Firewall settings")
        logger.info("     - Check antivirus network protection")
        logger.info("     - Try running as Administrator")
    
    logger.info("\n" + "=" * 60)
    
    if telegram_http_ok and (not bot_token or bot_api_ok):
        logger.info("✅ All checks passed! Network connectivity looks good.")
        return True
    else:
        logger.error("❌ Some connectivity issues detected. See details above.")
        return False


async def continuous_monitoring(interval: int = 30, bot_token: str = None):
    """Continuously monitor network connectivity"""
    logger.info(f"🔄 Starting continuous monitoring (checking every {interval}s)...")
    logger.info("   Press Ctrl+C to stop")
    
    try:
        while True:
            start_time = time.time()
            success = await check_telegram_api(bot_token)
            duration = time.time() - start_time
            
            status = "✅ OK" if success else "❌ FAILED"
            logger.info(f"{status} - Telegram API check completed in {duration:.2f}s")
            
            await asyncio.sleep(interval)
    except KeyboardInterrupt:
        logger.info("\n🛑 Monitoring stopped by user")


async def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Network connectivity checker for Telegram bot")
    parser.add_argument("bot_token", nargs="?", help="Bot token for API-specific checks")
    parser.add_argument("--monitor", action="store_true", help="Enable continuous monitoring")
    parser.add_argument("--interval", type=int, default=30, help="Monitoring interval in seconds")
    
    args = parser.parse_args()
    
    if args.monitor:
        await continuous_monitoring(args.interval, args.bot_token)
    else:
        success = await run_comprehensive_check(args.bot_token)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n👋 Goodbye!")
