# -*- coding: utf-8 -*-

from odoo import _, fields, models
from odoo.exceptions import UserError


class FreelanceProposal(models.Model):
    _name = 'freelance.proposal'
    _description = 'Freelance Proposal'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Proposal Name',
        required=True,
        index=True,
        tracking=True,
    )
    job_id = fields.Many2one(
        comodel_name='freelance.job',
        string='Job',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True,
    )
    freelancer_id = fields.Many2one(
        comodel_name='freelance.freelancer',
        string='Freelancer',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True,
    )
    contract_id = fields.Many2one(
        comodel_name='freelance.contract',
        string='Contract',
        readonly=True,
        copy=False,
        tracking=True,
    )
    cover_letter = fields.Text(
        string='Cover Letter',
    )
    bid_amount = fields.Float(
        string='Bid Amount',
        digits=(16, 2),
        tracking=True,
    )
    delivery_days = fields.Integer(
        string='Delivery Days',
        tracking=True,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('accepted', 'Accepted'),
            ('rejected', 'Rejected'),
        ],
        string='Status',
        default='draft',
        required=True,
        copy=False,
        index=True,
        tracking=True,
    )

    def action_accept(self):
        Contract = self.env['freelance.contract']
        for proposal in self:
            if proposal.state not in ('draft', 'submitted'):
                raise UserError(_('Only draft or submitted proposals can be accepted.'))

            contract = proposal.contract_id or Contract.search(
                [('proposal_id', '=', proposal.id)],
                limit=1,
            )
            if not contract:
                contract = Contract.create({
                    'name': proposal.name,
                    'proposal_id': proposal.id,
                    'freelancer_id': proposal.freelancer_id.id,
                    'job_id': proposal.job_id.id,
                    'client_id': proposal.job_id.client_id.id,
                    'agreed_amount': proposal.bid_amount,
                })

            proposal.write({
                'state': 'accepted',
                'contract_id': contract.id,
            })
            proposal.job_id.write({
                'state': 'in_progress',
                'freelancer_id': proposal.freelancer_id.id,
            })
            proposal.message_post(
                body=_('Proposal accepted and contract created.'),
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )

    def action_reject(self):
        for proposal in self:
            if proposal.state not in ('draft', 'submitted'):
                raise UserError(_('Only draft or submitted proposals can be rejected.'))
            proposal.state = 'rejected'
            proposal.message_post(
                body=_('Proposal rejected.'),
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
