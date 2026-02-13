# Security Policy

## Supported Versions

Currently supported versions:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please do the following:

1. **DO NOT** open a public issue
2. Email the maintainers at [your-security-email@example.com]
3. Include detailed information:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will respond within 48 hours and work with you to address the issue.

## Security Best Practices

When using Chronos-Feature-Mesh:

- **Never commit** `.env` files with sensitive credentials
- **Use environment variables** for Redis passwords and API keys
- **Enable authentication** on Redis in production
- **Use HTTPS** when deploying to production
- **Regularly update** dependencies
- **Monitor** API access logs
- **Implement rate limiting** for production deployments

## Disclosure Policy

- Security issues will be fixed as quickly as possible
- We will notify users via GitHub releases
- Credit will be given to reporters (unless they wish to remain anonymous)
