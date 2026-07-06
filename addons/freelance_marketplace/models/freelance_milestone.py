# -*- coding: utf-8 -*-

from odoo import _, fields, models


class FreelanceMilestone(models.Model):
    _name = 'freelance.milestone'
    _description = 'Freelance Milestone'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'due_date asc, id desc'

    name = fields.Char(
        string='Milestone Name',
        required=True,
        index=True,
        tracking=True,
    )
    project_id = fields.Many2one(
        comodel_name='freelance.project',
        string='Project',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True,
    )
    contract_id = fields.Many2one(
        comodel_name='freelance.contract',
        string='Contract',
        related='project_id.contract_id',
        store=True,
        readonly=True,
        index=True,
    )
    client_id = fields.Many2one(
        comodel_name='res.partner',
        string='Client',
        related='contract_id.client_id',
        store=True,
        readonly=True,
    )
    freelancer_id = fields.Many2one(
        comodel_name='freelance.freelancer',
        string='Freelancer',
        related='contract_id.freelancer_id',
        store=True,
        readonly=True,
    )
    description = fields.Text(
        string='Description',
    )
    due_date = fields.Date(
        string='Due Date',
        tracking=True,
    )
    amount = fields.Float(
        string='Amount',
        digits=(16, 2),
        tracking=True,
    )
    escrow_state = fields.Selection(
        selection=[
            ('not_funded', 'Not Funded'),
            ('funded', 'Funded'),
            ('released', 'Released'),
        ],
        string='Escrow Status',
        default='not_funded',
        required=True,
        copy=False,
        index=True,
        tracking=True,
    )
    state = fields.Selection(
        selection=[
            ('pending', 'Pending'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        string='Status',
        default='pending',
        required=True,
        copy=False,
        index=True,
        tracking=True,
    )
    submission_ids = fields.One2many(
        comodel_name='freelance.submission',
        inverse_name='milestone_id',
        string='Submissions',
    )
    submission_count = fields.Integer(
        string='Submission Count',
        compute='_compute_submission_count',
    )

    def _compute_submission_count(self):
        submission_data = self.env['freelance.submission']._read_group(
            [('milestone_id', 'in', self.ids)],
            ['milestone_id'],
            ['__count'],
        )
        counts = {milestone.id: count for milestone, count in submission_data}
        for milestone in self:
            milestone.submission_count = counts.get(milestone.id, 0)

    def _post_project_message(self, body):
        for milestone in self:
            if milestone.project_id:
                milestone.project_id._post_workflow_message(body)

    def action_fund_milestone(self):
        for milestone in self:
            milestone.escrow_state = 'funded'
            milestone.message_post(
                body=_('Milestone funded.'),
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )

    def action_submit(self):
        for milestone in self:
            milestone.state = 'submitted'
            body = _('Milestone "%(name)s" has been submitted.', name=milestone.name)
            milestone.message_post(
                body=body,
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
            milestone._post_project_message(body)

    def action_approve(self):
        for milestone in self:
            milestone.write({
                'state': 'approved',
                'escrow_state': 'released',
            })
            milestone.message_post(
                body=_('Milestone approved.'),
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
            milestone._post_project_message(_('Milestone approved.'))
            milestone._check_project_completion()

    def action_reject(self):
        for milestone in self:
            milestone.state = 'rejected'
            body = _('Milestone "%(name)s" rejected.', name=milestone.name)
            milestone.message_post(
                body=body,
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
            milestone._post_project_message(body)

    def _check_project_completion(self):
        for milestone in self:
            project = milestone.project_id
            milestones = project.milestone_ids
            if milestones and all(m.state == 'approved' for m in milestones):
                project.write({'state': 'completed'})
                project._post_workflow_message(
                    _('Project automatically completed because all milestones were approved.'),
                )

    def action_view_submissions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Submissions'),
            'res_model': 'freelance.submission',
            'view_mode': 'list,form',
            'domain': [('milestone_id', '=', self.id)],
            'context': {
                'default_milestone_id': self.id,
                'default_freelancer_id': self.freelancer_id.id,
            },
        }
