# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class FreelanceReview(models.Model):
    _name = 'freelance.review'
    _description = 'Freelance Review'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'review_date desc, id desc'

    name = fields.Char(
        string='Review Title',
        required=True,
        index=True,
        tracking=True,
    )
    project_id = fields.Many2one(
        comodel_name='freelance.project',
        string='Project',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    freelancer_id = fields.Many2one(
        comodel_name='freelance.freelancer',
        string='Freelancer',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    client_id = fields.Many2one(
        comodel_name='res.partner',
        string='Client',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    rating = fields.Integer(
        string='Rating',
        required=True,
        tracking=True,
    )
    feedback = fields.Text(
        string='Feedback',
        tracking=True,
    )
    review_date = fields.Date(
        string='Review Date',
        default=fields.Date.context_today,
        tracking=True,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('published', 'Published'),
        ],
        string='Status',
        default='draft',
        required=True,
        copy=False,
        index=True,
        tracking=True,
    )

    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.project_id:
            self.freelancer_id = self.project_id.freelancer_id
            self.client_id = self.project_id.client_id

    @api.constrains('rating')
    def _check_rating(self):
        for review in self:
            if review.rating < 1 or review.rating > 5:
                raise ValidationError(_('Rating must be between 1 and 5.'))

    @api.constrains('project_id')
    def _check_project_completed(self):
        for review in self:
            if review.project_id.state != 'completed':
                raise ValidationError(
                    _('Reviews can only be created for completed projects.'),
                )

    def _post_review_messages(self):
        for review in self:
            body = _('Client left a %(stars)s-star review.', stars=review.rating)
            review.message_post(
                body=body,
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
            if review.project_id:
                review.project_id._post_workflow_message(body)

    @api.model_create_multi
    def create(self, vals_list):
        reviews = super().create(vals_list)
        reviews._post_review_messages()
        return reviews

    def action_publish(self):
        for review in self:
            review.state = 'published'
            review.message_post(
                body=_('Review published.'),
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
