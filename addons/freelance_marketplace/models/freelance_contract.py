# -*- coding: utf-8 -*-

from odoo import _, api, fields, models


class FreelanceContract(models.Model):
    _name = 'freelance.contract'
    _description = 'Freelance Contract'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start_date desc, id desc'

    name = fields.Char(
        string='Contract Name',
        required=True,
        index=True,
        tracking=True,
    )
    job_id = fields.Many2one(
        comodel_name='freelance.job',
        string='Job',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    proposal_id = fields.Many2one(
        comodel_name='freelance.proposal',
        string='Proposal',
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
    start_date = fields.Date(
        string='Start Date',
        tracking=True,
    )
    end_date = fields.Date(
        string='End Date',
        tracking=True,
    )
    agreed_amount = fields.Float(
        string='Agreed Amount',
        digits=(16, 2),
        tracking=True,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('active', 'Active'),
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

    def _post_contract_activated_messages(self):
        for contract in self:
            contract.message_post(
                body=_('Contract is now active.'),
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )

    @api.model_create_multi
    def create(self, vals_list):
        contracts = super().create(vals_list)
        active_contracts = contracts.filtered(lambda c: c.state == 'active')
        active_contracts._post_contract_activated_messages()
        active_contracts._create_project_from_contract()
        return contracts

    def write(self, vals):
        activating = self.env['freelance.contract']
        if vals.get('state') == 'active':
            activating = self.filtered(lambda c: c.state != 'active')
        res = super().write(vals)
        if vals.get('state') == 'active':
            activating._post_contract_activated_messages()
            activating._create_project_from_contract()
        return res

    def _create_project_from_contract(self):
        Project = self.env['freelance.project']
        for contract in self.filtered(lambda c: c.state == 'active'):
            if Project.search_count([('contract_id', '=', contract.id)]):
                continue
            project = Project.create({
                'name': 'Project - %s' % contract.name,
                'contract_id': contract.id,
                'freelancer_id': contract.freelancer_id.id,
                'client_id': contract.client_id.id,
            })
            project._post_workflow_message(
                _('Proposal accepted and project created.'),
            )
