# -*- coding: utf-8 -*-

from odoo import api, fields, models


class FreelanceJob(models.Model):
    _name = 'freelance.job'
    _description = 'Freelance Job'
    _order = 'deadline asc, id desc'

    name = fields.Char(
        string='Job Title',
        required=True,
        index=True,
    )
    client_id = fields.Many2one(
        comodel_name='res.partner',
        string='Client',
        required=True,
        ondelete='restrict',
        index=True,
    )
    freelancer_id = fields.Many2one(
        comodel_name='freelance.freelancer',
        string='Assigned Freelancer',
        ondelete='set null',
        index=True,
    )
    description = fields.Text(
        string='Description',
    )
    required_skills = fields.Text(
        string='Required Skills',
        help='Comma-separated list of skills required for this job.',
    )
    skill_list = fields.Json(
        string='Skill Tags',
        compute='_compute_skill_list',
    )
    budget = fields.Float(
        string='Budget',
        digits=(16, 2),
    )
    deadline = fields.Date(
        string='Deadline',
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('open', 'Open'),
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
        copy=False,
        index=True,
    )
    website_url = fields.Char(
        string='Website URL',
        compute='_compute_website_url',
    )
    proposal_count = fields.Integer(
        string='Proposal Count',
        compute='_compute_proposal_contract_counts',
    )
    contract_count = fields.Integer(
        string='Contract Count',
        compute='_compute_proposal_contract_counts',
    )

    @api.depends('required_skills')
    def _compute_skill_list(self):
        for job in self:
            job.skill_list = [
                skill.strip()
                for skill in (job.required_skills or '').split(',')
                if skill.strip()
            ]

    @api.depends('name')
    def _compute_website_url(self):
        for job in self:
            job.website_url = '/jobs/%s' % self.env['ir.http']._slug(job)

    def _compute_proposal_contract_counts(self):
        proposal_data = self.env['freelance.proposal']._read_group(
            [('job_id', 'in', self.ids)],
            ['job_id'],
            ['__count'],
        )
        contract_data = self.env['freelance.contract']._read_group(
            [('job_id', 'in', self.ids)],
            ['job_id'],
            ['__count'],
        )
        proposal_counts = {job.id: count for job, count in proposal_data}
        contract_counts = {job.id: count for job, count in contract_data}
        for job in self:
            job.proposal_count = proposal_counts.get(job.id, 0)
            job.contract_count = contract_counts.get(job.id, 0)

    def _get_website_related_jobs(self, limit=3):
        """Return related open jobs for the public detail page."""
        self.ensure_one()
        Job = self.env['freelance.job'].sudo()
        base_domain = [
            ('state', '=', 'open'),
            ('id', '!=', self.id),
        ]
        related = Job.search(
            base_domain + [('client_id', '=', self.client_id.id)],
            limit=limit,
            order='deadline asc, id desc',
        )
        if len(related) < limit:
            related |= Job.search(
                base_domain + [('id', 'not in', related.ids)],
                limit=limit - len(related),
                order='deadline asc, id desc',
            )
        return related

    def action_view_proposals(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Proposals',
            'res_model': 'freelance.proposal',
            'view_mode': 'list,form',
            'domain': [('job_id', '=', self.id)],
            'context': {'default_job_id': self.id},
        }

    def action_view_contracts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Contracts',
            'res_model': 'freelance.contract',
            'view_mode': 'list,form',
            'domain': [('job_id', '=', self.id)],
            'context': {'default_job_id': self.id},
        }
