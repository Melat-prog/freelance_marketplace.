# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class FreelanceProject(models.Model):
    _name = 'freelance.project'
    _description = 'Freelance Project'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'deadline asc, id desc'

    name = fields.Char(
        string='Project Name',
        required=True,
        index=True,
        tracking=True,
    )
    contract_id = fields.Many2one(
        comodel_name='freelance.contract',
        string='Contract',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    freelancer_id = fields.Many2one(
        comodel_name='freelance.freelancer',
        string='Freelancer',
        ondelete='set null',
        index=True,
        tracking=True,
    )
    client_id = fields.Many2one(
        comodel_name='res.partner',
        string='Client',
        ondelete='set null',
        index=True,
        tracking=True,
    )
    budget = fields.Float(
        string='Budget',
        related='contract_id.agreed_amount',
        store=True,
        readonly=True,
        tracking=True,
        digits=(16, 2),
    )
    start_date = fields.Date(
        string='Start Date',
        tracking=True,
    )
    deadline = fields.Date(
        string='Deadline',
        tracking=True,
    )
    progress = fields.Float(
        string='Progress',
        compute='_compute_progress',
        store=True,
        digits=(16, 2),
        tracking=True,
    )
    deliverable_ids = fields.One2many(
        comodel_name='freelance.deliverable',
        inverse_name='project_id',
        string='Deliverables',
    )
    deliverable_count = fields.Integer(
        string='Deliverable Count',
        compute='_compute_deliverable_count',
    )
    milestone_ids = fields.One2many(
        comodel_name='freelance.milestone',
        inverse_name='project_id',
        string='Milestones',
    )
    milestone_count = fields.Integer(
        string='Milestone Count',
        compute='_compute_milestone_count',
    )
    submission_count = fields.Integer(
        string='Submission Count',
        compute='_compute_submission_review_counts',
    )
    review_count = fields.Integer(
        string='Review Count',
        compute='_compute_submission_review_counts',
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('active', 'Active'),
            ('review', 'Review'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
        copy=False,
        index=True,
        tracking=True,
    )

    @api.depends('milestone_ids.state')
    def _compute_progress(self):
        for project in self:
            milestones = project.milestone_ids
            total = len(milestones)
            if not total:
                project.progress = 0.0
            else:
                approved = len(milestones.filtered(lambda m: m.state == 'approved'))
                project.progress = (approved / total) * 100.0

    def _compute_deliverable_count(self):
        deliverable_data = self.env['freelance.deliverable']._read_group(
            [('project_id', 'in', self.ids)],
            ['project_id'],
            ['__count'],
        )
        counts = {project.id: count for project, count in deliverable_data}
        for project in self:
            project.deliverable_count = counts.get(project.id, 0)

    def _compute_milestone_count(self):
        milestone_data = self.env['freelance.milestone']._read_group(
            [('project_id', 'in', self.ids)],
            ['project_id'],
            ['__count'],
        )
        counts = {project.id: count for project, count in milestone_data}
        for project in self:
            project.milestone_count = counts.get(project.id, 0)

    @api.depends('milestone_ids.submission_ids', 'milestone_ids')
    def _compute_submission_review_counts(self):
        review_data = self.env['freelance.review']._read_group(
            [('project_id', 'in', self.ids)],
            ['project_id'],
            ['__count'],
        )
        review_counts = {project.id: count for project, count in review_data}
        for project in self:
            project.submission_count = sum(
                len(milestone.submission_ids) for milestone in project.milestone_ids
            )
            project.review_count = review_counts.get(project.id, 0)

    def _post_workflow_message(self, body):
        self.message_post(
            body=body,
            message_type='notification',
            subtype_xmlid='mail.mt_note',
        )

    def _subscribe_project_followers(self):
        for project in self:
            partner_ids = []
            if project.client_id:
                partner_ids.append(project.client_id.id)
            if project.freelancer_id.partner_id:
                partner_ids.append(project.freelancer_id.partner_id.id)
            if partner_ids:
                project.message_subscribe(partner_ids=partner_ids)

    @api.model_create_multi
    def create(self, vals_list):
        projects = super().create(vals_list)
        projects._subscribe_project_followers()
        projects._create_initial_milestone()
        return projects

    def _create_initial_milestone(self):
        Milestone = self.env['freelance.milestone']
        for project in self:
            amount = 0.0
            if project.contract_id.agreed_amount:
                amount = project.contract_id.agreed_amount * 0.5
            elif project.contract_id.job_id.budget:
                amount = project.contract_id.job_id.budget * 0.5
            Milestone.create({
                'name': _('Initial Milestone'),
                'project_id': project.id,
                'amount': amount,
                'due_date': project.deadline,
            })

    def action_start(self):
        for project in self:
            project.state = 'active'
            project._post_workflow_message(_('Project started.'))

    def action_review(self):
        for project in self:
            project.state = 'review'
            project._post_workflow_message(_('Project sent to review.'))

    def action_complete(self):
        for project in self:
            project.state = 'completed'
            project._post_workflow_message(_('Project marked as completed.'))

    def action_cancel(self):
        for project in self:
            project.state = 'cancelled'
            project._post_workflow_message(_('Project cancelled.'))

    def action_view_deliverables(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Deliverables'),
            'res_model': 'freelance.deliverable',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id)],
            'context': {'default_project_id': self.id},
        }

    def action_view_milestones(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Milestones'),
            'res_model': 'freelance.milestone',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id)],
            'context': {
                'default_project_id': self.id,
                'default_contract_id': self.contract_id.id,
            },
        }

    def action_view_submissions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Submissions'),
            'res_model': 'freelance.submission',
            'view_mode': 'list,form',
            'domain': [('milestone_id.project_id', '=', self.id)],
            'context': {
                'default_freelancer_id': self.freelancer_id.id,
            },
        }

    def action_view_reviews(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reviews'),
            'res_model': 'freelance.review',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id)],
            'context': {
                'default_project_id': self.id,
                'default_freelancer_id': self.freelancer_id.id,
                'default_client_id': self.client_id.id,
            },
        }

    def action_create_review(self):
        self.ensure_one()
        if self.state != 'completed':
            raise UserError(_('Reviews can only be created for completed projects.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Review'),
            'res_model': 'freelance.review',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_name': _('Review for %s') % self.name,
                'default_project_id': self.id,
                'default_freelancer_id': self.freelancer_id.id,
                'default_client_id': self.client_id.id,
                'default_review_date': fields.Date.context_today(self),
            },
        }
