# Overview

This is a Flask-based cash flow management system for Patrus Transportes (a transportation company). The application provides comprehensive financial tracking with user authentication, transaction management, categorization, and reporting capabilities. It's designed specifically for transportation businesses to monitor income and expenses, with features for vehicle-specific tracking and route management.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Web Framework
- **Flask**: Chosen as the primary web framework for its simplicity and flexibility
- **Flask-SQLAlchemy**: ORM integration for database operations with declarative base model approach
- **Flask-Login**: Session management and user authentication state tracking
- **Flask-Dance**: OAuth integration specifically configured for Replit authentication

## Authentication & Authorization
- **Replit OAuth**: Primary authentication provider using Flask-Dance
- **Session-based Authentication**: Flask-Login manages user sessions with permanent session configuration
- **Custom Storage**: UserSessionStorage class implements BaseStorage for OAuth token management
- **User Model**: Custom User model with UserMixin for Flask-Login integration

## Database Design
- **SQLAlchemy ORM**: Database abstraction with automatic table creation on startup
- **User Management**: Users table with profile information and creation/update timestamps
- **OAuth Storage**: Separate OAuth table for token management with unique constraints
- **Transaction System**: Transactions table with foreign keys to users and categories
- **Category System**: Categories table with default category support for transaction classification

## Frontend Architecture
- **Jinja2 Templates**: Server-side rendering with template inheritance
- **Bootstrap 5**: Dark theme UI framework with responsive design
- **Font Awesome**: Icon library for consistent visual elements
- **Custom CSS**: Transportation company branding with custom color scheme
- **Vanilla JavaScript**: Form validation, currency formatting, and UI enhancements

## Application Structure
- **Modular Design**: Separated concerns with app.py (core), routes.py (endpoints), models.py (data), and replit_auth.py (authentication)
- **Configuration**: Environment-based configuration for database URLs and session secrets
- **Error Handling**: Custom 403 error page for authentication issues
- **Logging**: Debug-level logging configured for development

## Data Management
- **Transaction Types**: Support for "entrada" (income) and "saida" (expense) transactions
- **Financial Calculations**: Real-time balance calculations with decimal precision
- **Date-based Filtering**: Monthly and yearly reporting capabilities
- **Category Management**: Default categories with extensible category system

# External Dependencies

## Core Framework Dependencies
- **Flask**: Web application framework
- **Flask-SQLAlchemy**: Database ORM integration
- **Flask-Login**: User session management
- **Flask-Dance**: OAuth authentication provider
- **Werkzeug**: WSGI utilities and proxy fix middleware

## Authentication Services
- **Replit OAuth**: External authentication provider for user login
- **JWT**: Token handling for authentication workflows

## Database
- **SQLAlchemy**: Database abstraction layer
- **Database URL**: Configured via environment variable (supports PostgreSQL, SQLite, etc.)
- **Connection Pooling**: Configured with pool recycling and pre-ping for reliability

## Frontend Libraries
- **Bootstrap 5**: CSS framework with dark theme variant from Replit CDN
- **Font Awesome 6.4.0**: Icon library from CDN
- **Bootstrap JavaScript**: Client-side components and interactions

## Development Tools
- **Python Logging**: Built-in logging for debugging and monitoring
- **Environment Variables**: Configuration management for secrets and database connections
- **WSGI**: ProxyFix middleware for proper header handling in production environments