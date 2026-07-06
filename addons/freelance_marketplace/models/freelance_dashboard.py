# -*- coding: utf-8 -*-

from odoo import api, fields, models


class FreelanceDashboard(models.Model):
    _name = 'freelance.dashboard'
    _description = 'Freelance Marketplace Dashboard'

    name = fields.Char(
        string='Name',
        default='Marketplace Dashboard',
        readonly=True,
    )
    total_freelancers = fields.Integer(
        string='Total Freelancers',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    total_jobs = fields.Integer(
        string='Total Jobs',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    total_proposals = fields.Integer(
        string='Total Proposals',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    total_contracts = fields.Integer(
        string='Total Contracts',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    total_projects = fields.Integer(
        string='Total Projects',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    total_reviews = fields.Integer(
        string='Total Reviews',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    active_projects = fields.Integer(
        string='Active Projects',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    completed_projects = fields.Integer(
        string='Completed Projects',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    average_rating = fields.Float(
        string='Average Rating',
        compute='_compute_marketplace_stats',
        readonly=True,
        digits=(16, 2),
    )
    total_milestones = fields.Integer(
        string='Total Milestones',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    approved_milestones = fields.Integer(
        string='Approved Milestones',
        compute='_compute_marketplace_stats',
        readonly=True,
    )
    milestone_completion_rate = fields.Float(
        string='Milestone Completion',
        compute='_compute_marketplace_stats',
        readonly=True,
        digits=(16, 2),
    )
    average_project_progress = fields.Float(
        string='Average Project Progress',
        compute='_compute_marketplace_stats',
        readonly=True,
        digits=(16, 2),
    )

    @api.depends()
    def _compute_marketplace_stats(self):
        Freelancer = self.env['freelance.freelancer']
        Job = self.env['freelance.job']
        Proposal = self.env['freelance.proposal']
        Contract = self.env['freelance.contract']
        Project = self.env['freelance.project']
        Review = self.env['freelance.review']
        Milestone = self.env['freelance.milestone']

        total_freelancers = Freelancer.search_count([])
        total_jobs = Job.search_count([])
        total_proposals = Proposal.search_count([])
        total_contracts = Contract.search_count([])
        total_projects = Project.search_count([])
        total_reviews = Review.search_count([])
        active_projects = Project.search_count([('state', '=', 'active')])
        completed_projects = Project.search_count([('state', '=', 'completed')])

        published_reviews = Review.search([('state', '=', 'published')])
        if published_reviews:
            average_rating = sum(published_reviews.mapped('rating')) / len(published_reviews)
        else:
            average_rating = 0.0

        total_milestones = Milestone.search_count([])
        approved_milestones = Milestone.search_count([('state', '=', 'approved')])
        if total_milestones:
            milestone_completion_rate = (approved_milestones / total_milestones) * 100.0
        else:
            milestone_completion_rate = 0.0

        projects = Project.search([])
        if projects:
            average_project_progress = sum(projects.mapped('progress')) / len(projects)
        else:
            average_project_progress = 0.0

        for dashboard in self:
            dashboard.total_freelancers = total_freelancers
            dashboard.total_jobs = total_jobs
            dashboard.total_proposals = total_proposals
            dashboard.total_contracts = total_contracts
            dashboard.total_projects = total_projects
            dashboard.total_reviews = total_reviews
            dashboard.active_projects = active_projects
            dashboard.completed_projects = completed_projects
            dashboard.average_rating = average_rating
            dashboard.total_milestones = total_milestones
            dashboard.approved_milestones = approved_milestones
            dashboard.milestone_completion_rate = milestone_completion_rate
            dashboard.average_project_progress = average_project_progress
