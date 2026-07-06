# -*- coding: utf-8 -*-
{
    'name': 'Freelance Marketplace ERP',
    'version': '19.0.1.0.0',
    'category': 'Services',
    'summary': 'AI-Powered Freelance Marketplace ERP',
    'description': """
Freelance Marketplace ERP
=========================
An Upwork/Fiverr-style marketplace built on Odoo 19, integrating:

* CRM — lead and opportunity management
* Project Management — job delivery workflows
* Website — public marketplace frontend
* Portal — client and freelancer dashboards
* Documents — contract and deliverable storage
* Discuss — real-time collaboration

This module is under incremental development. Business models and
workflows will be added in subsequent iterations.
    """,
    'author': 'Freelance Marketplace Team',
    'website': 'https://www.example.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'website',
        'portal',
    ],
    'data': [
        'security/freelance_marketplace_security.xml',
        'security/ir.model.access.csv',
        'views/freelance_dashboard_views.xml',
        'views/freelance_freelancer_views.xml',
        'views/freelance_job_views.xml',
        'views/freelance_proposal_views.xml',
        'views/freelance_contract_views.xml',
        'views/freelance_project_views.xml',
        'views/freelance_milestone_views.xml',
        'views/freelance_submission_views.xml',
        'views/freelance_deliverable_views.xml',
        'views/freelance_review_views.xml',
        'views/freelance_marketplace_menus.xml',
        'data/freelance_marketplace_activity_data.xml',
        'data/freelance_marketplace_data.xml',
        'views/website/layout_templates.xml',
        'views/website/browse_components.xml',
        'views/website/home_templates.xml',
        'views/website/jobs_templates.xml',
        'views/website/freelancers_templates.xml',
        'views/website/about_templates.xml',
        'views/website/contact_templates.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'freelance_marketplace/static/src/css/freelance_marketplace.css',
        ],
        'web.assets_frontend': [
            'freelance_marketplace/static/src/css/freelance_marketplace_frontend.css',
        ],
    },
    'application': True,
    'installable': True,
    'auto_install': False,
    'sequence': 10,
}