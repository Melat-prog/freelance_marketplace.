# -*- coding: utf-8 -*-

from odoo import api, fields, models


class FreelanceFreelancer(models.Model):
    _name = 'freelance.freelancer'
    _description = 'Freelancer Profile'
    _order = 'name'

    name = fields.Char(
        string='Display Name',
        required=True,
        index=True,
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Contact',
        ondelete='restrict',
        help='Linked contact record for this freelancer.',
    )
    bio = fields.Text(
        string='Biography',
    )
    skills = fields.Text(
        string='Skills',
        help='Comma-separated list of skills or areas of expertise.',
    )
    skill_list = fields.Json(
        string='Skill Tags',
        compute='_compute_skill_list',
    )
    hourly_rate = fields.Float(
        string='Hourly Rate',
        digits=(16, 2),
    )
    review_ids = fields.One2many(
        comodel_name='freelance.review',
        inverse_name='freelancer_id',
        string='Reviews',
    )
    review_count = fields.Integer(
        string='Review Count',
        compute='_compute_review_stats',
    )
    rating = fields.Float(
        string='Rating',
        compute='_compute_review_stats',
        store=True,
        digits=(16, 2),
    )
    rating_stars = fields.Char(
        string='Stars',
        compute='_compute_rating_stars',
    )
    experience_level = fields.Selection(
        selection=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('expert', 'Expert'),
        ],
        string='Experience Level',
    )
    is_available = fields.Boolean(
        string='Available',
        default=True,
    )
    portfolio_url = fields.Char(
        string='Portfolio URL',
    )
    website_url = fields.Char(
        string='Website URL',
        compute='_compute_website_url',
    )
    project_count = fields.Integer(
        string='Project Count',
        compute='_compute_project_contract_counts',
    )
    completed_project_count = fields.Integer(
        string='Completed Projects',
        compute='_compute_project_contract_counts',
    )
    contract_count = fields.Integer(
        string='Contract Count',
        compute='_compute_project_contract_counts',
    )

    @api.depends('skills')
    def _compute_skill_list(self):
        for freelancer in self:
            freelancer.skill_list = [
                skill.strip()
                for skill in (freelancer.skills or '').split(',')
                if skill.strip()
            ]

    @api.depends('name')
    def _compute_website_url(self):
        for freelancer in self:
            freelancer.website_url = '/freelancers/%s' % self.env['ir.http']._slug(
                freelancer,
            )

    def _compute_project_contract_counts(self):
        project_data = self.env['freelance.project']._read_group(
            [('freelancer_id', 'in', self.ids)],
            ['freelancer_id'],
            ['__count'],
        )
        completed_data = self.env['freelance.project']._read_group(
            [
                ('freelancer_id', 'in', self.ids),
                ('state', '=', 'completed'),
            ],
            ['freelancer_id'],
            ['__count'],
        )
        contract_data = self.env['freelance.contract']._read_group(
            [('freelancer_id', 'in', self.ids)],
            ['freelancer_id'],
            ['__count'],
        )
        project_counts = {
            freelancer.id: count for freelancer, count in project_data
        }
        completed_counts = {
            freelancer.id: count for freelancer, count in completed_data
        }
        contract_counts = {
            freelancer.id: count for freelancer, count in contract_data
        }
        for freelancer in self:
            freelancer.project_count = project_counts.get(freelancer.id, 0)
            freelancer.completed_project_count = completed_counts.get(
                freelancer.id, 0,
            )
            freelancer.contract_count = contract_counts.get(freelancer.id, 0)

    @api.depends('review_ids.rating', 'review_ids.state')
    def _compute_review_stats(self):
        for freelancer in self:
            freelancer.review_count = len(freelancer.review_ids)
            published_reviews = freelancer.review_ids.filtered(
                lambda review: review.state == 'published',
            )
            if published_reviews:
                freelancer.rating = (
                    sum(published_reviews.mapped('rating')) / len(published_reviews)
                )
            else:
                freelancer.rating = 0.0

    @api.depends('rating')
    def _compute_rating_stars(self):
        for freelancer in self:
            filled = max(0, min(5, round(freelancer.rating)))
            freelancer.rating_stars = '★' * filled + '☆' * (5 - filled)

    def _get_website_related_freelancers(self, limit=3):
        """Return related freelancers for the public profile page."""
        self.ensure_one()
        Freelancer = self.env['freelance.freelancer'].sudo()
        base_domain = [('id', '!=', self.id)]
        related = Freelancer.search(
            base_domain + [('experience_level', '=', self.experience_level)],
            limit=limit,
            order='rating desc, name asc',
        )
        if len(related) < limit:
            related |= Freelancer.search(
                base_domain + [('id', 'not in', related.ids)],
                limit=limit - len(related),
                order='rating desc, name asc',
            )
        return related

    def action_view_reviews(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Reviews',
            'res_model': 'freelance.review',
            'view_mode': 'list,form',
            'domain': [('freelancer_id', '=', self.id)],
            'context': {'default_freelancer_id': self.id},
        }

    def action_view_projects(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Projects',
            'res_model': 'freelance.project',
            'view_mode': 'kanban,list,form',
            'domain': [('freelancer_id', '=', self.id)],
            'context': {'default_freelancer_id': self.id},
        }

    def action_view_contracts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Contracts',
            'res_model': 'freelance.contract',
            'view_mode': 'list,form',
            'domain': [('freelancer_id', '=', self.id)],
            'context': {'default_freelancer_id': self.id},
        }
