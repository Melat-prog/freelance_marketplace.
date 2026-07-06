# -*- coding: utf-8 -*-

from odoo import _, api, fields, models


class FreelanceSubmission(models.Model):
    _name = 'freelance.submission'
    _description = 'Freelance Submission'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'upload_date desc, id desc'

    name = fields.Char(
        string='Submission Name',
        index=True,
        tracking=True,
    )
    milestone_id = fields.Many2one(
        comodel_name='freelance.milestone',
        string='Milestone',
        ondelete='cascade',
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
    comments = fields.Text(
        string='Comments',
    )
    attachment = fields.Binary(
        string='Attachment',
    )
    attachment_filename = fields.Char(
        string='Attachment Filename',
    )
    upload_date = fields.Datetime(
        string='Upload Date',
        readonly=True,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        string='Status',
        default='draft',
        required=True,
        copy=False,
        index=True,
        tracking=True,
    )

    @api.onchange('milestone_id')
    def _onchange_milestone_id(self):
        if self.milestone_id and self.milestone_id.project_id.freelancer_id:
            self.freelancer_id = self.milestone_id.project_id.freelancer_id

    def action_submit(self):
        for submission in self:
            submission.write({
                'state': 'submitted',
                'upload_date': fields.Datetime.now(),
            })
            submission.message_post(
                body=_('Submission "%(name)s" has been submitted.', name=submission.name or submission.id),
                message_type='notification',
            )

    def action_approve(self):
        for submission in self:
            submission.state = 'approved'
            submission.message_post(
                body=_('Submission "%(name)s" has been approved.', name=submission.name or submission.id),
                message_type='notification',
            )

    def action_reject(self):
        for submission in self:
            submission.state = 'rejected'
