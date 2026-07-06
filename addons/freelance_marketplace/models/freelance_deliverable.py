# -*- coding: utf-8 -*-

from odoo import fields, models


class FreelanceDeliverable(models.Model):
    _name = 'freelance.deliverable'
    _description = 'Freelance Deliverable'
    _order = 'id desc'

    name = fields.Char(
        string='Deliverable Name',
        required=True,
        index=True,
    )
    project_id = fields.Many2one(
        comodel_name='freelance.project',
        string='Project',
        required=True,
        ondelete='cascade',
        index=True,
    )
    description = fields.Text(
        string='Description',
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
    )

    def action_submit(self):
        for deliverable in self:
            deliverable.state = 'submitted'

    def action_approve(self):
        for deliverable in self:
            deliverable.state = 'approved'

    def action_reject(self):
        for deliverable in self:
            deliverable.state = 'rejected'
