# -*- coding: utf-8 -*-

import datetime
from urllib.parse import urlencode

from odoo import http
from odoo.http import request


class FreelanceMarketplaceController(http.Controller):
    """Public website routes for the freelance marketplace."""

    _JOBS_PER_PAGE = 12
    _FREELANCERS_PER_PAGE = 12

    _JOB_SORT_OPTIONS = {
        'newest': 'create_date desc, id desc',
        'highest_budget': 'budget desc, name asc',
        'lowest_budget': 'budget asc, name asc',
        'alphabetical': 'name asc, id desc',
    }
    _FREELANCER_SORT_OPTIONS = {
        'newest': 'create_date desc, id desc',
        'highest_rated': 'rating desc, name asc',
        'alphabetical': 'name asc, id desc',
    }

    def _get_marketplace_stats(self):
        """Return platform statistics from the dashboard singleton."""
        dashboard = request.env.ref(
            'freelance_marketplace.freelance_dashboard_main',
        ).sudo()
        return {
            'total_freelancers': dashboard.total_freelancers,
            'total_jobs': dashboard.total_jobs,
            'total_projects': dashboard.total_projects,
            'total_contracts': dashboard.total_contracts,
            'average_rating': dashboard.average_rating,
            'completed_projects': dashboard.completed_projects,
        }

    def _website_values(self, page_name, **extra):
        """Build common template values for marketplace pages."""
        values = {
            'page_name': page_name,
            'stats': self._get_marketplace_stats(),
            'current_year': datetime.date.today().year,
        }
        values.update(extra)
        return values

    def _get_search_param(self, kwargs, key, default=''):
        """Return a stripped GET parameter value."""
        return (kwargs.get(key) or default).strip()

    def _build_jobs_domain(self, kwargs):
        """Build an ORM domain for the public jobs listing."""
        domain = []
        state = self._get_search_param(kwargs, 'state')
        if state:
            domain.append(('state', '=', state))
        else:
            domain.append(('state', '=', 'open'))

        search = self._get_search_param(kwargs, 'search')
        if search:
            domain += [
                '|', '|', '|',
                ('name', 'ilike', search),
                ('description', 'ilike', search),
                ('required_skills', 'ilike', search),
                ('client_id.name', 'ilike', search),
            ]

        budget_min = self._get_search_param(kwargs, 'budget_min')
        if budget_min:
            try:
                domain.append(('budget', '>=', float(budget_min)))
            except ValueError:
                pass

        budget_max = self._get_search_param(kwargs, 'budget_max')
        if budget_max:
            try:
                domain.append(('budget', '<=', float(budget_max)))
            except ValueError:
                pass

        return domain

    def _build_freelancers_domain(self, kwargs):
        """Build an ORM domain for the public freelancers listing."""
        domain = []

        search = self._get_search_param(kwargs, 'search')
        if search:
            domain += [
                '|', '|',
                ('name', 'ilike', search),
                ('bio', 'ilike', search),
                ('skills', 'ilike', search),
            ]

        experience = self._get_search_param(kwargs, 'experience_level')
        if experience:
            domain.append(('experience_level', '=', experience))

        availability = kwargs.get('availability')
        if availability == 'available':
            domain.append(('is_available', '=', True))
        elif availability == 'unavailable':
            domain.append(('is_available', '=', False))

        rating_min = self._get_search_param(kwargs, 'rating_min')
        if rating_min:
            try:
                domain.append(('rating', '>=', float(rating_min)))
            except ValueError:
                pass

        return domain

    def _get_sort_order(self, sort_key, sort_options, default='newest'):
        """Resolve a sort key to an ORM order string."""
        key = sort_key or default
        if key not in sort_options:
            key = default
        return sort_options[key], key

    def _build_pager(self, url, total, page, step, url_args):
        """Build a website pager preserving active filters."""
        clean_args = {
            key: value
            for key, value in url_args.items()
            if value not in (None, '', False) and key != 'page'
        }
        return request.website.pager(
            url=url,
            total=total,
            page=page,
            step=step,
            url_args=clean_args,
        )

    def _build_search_context(self, kwargs, sort_options, default_sort):
        """Return filter values for QWeb search forms."""
        sort = self._get_search_param(kwargs, 'sort') or default_sort
        if sort not in sort_options:
            sort = default_sort
        return {
            'search': self._get_search_param(kwargs, 'search'),
            'sort': sort,
            'state': self._get_search_param(kwargs, 'state', 'open'),
            'budget_min': self._get_search_param(kwargs, 'budget_min'),
            'budget_max': self._get_search_param(kwargs, 'budget_max'),
            'experience_level': self._get_search_param(kwargs, 'experience_level'),
            'availability': self._get_search_param(kwargs, 'availability'),
            'rating_min': self._get_search_param(kwargs, 'rating_min'),
        }

    @http.route(
        '/',
        type='http',
        auth='public',
        website=True,
        sitemap=True,
        priority=20,
    )
    def marketplace_home(self, **kwargs):
        Job = request.env['freelance.job'].sudo()
        Freelancer = request.env['freelance.freelancer'].sudo()

        featured_jobs = Job.search(
            [('state', '=', 'open')],
            limit=6,
            order='deadline asc, id desc',
        )
        featured_freelancers = Freelancer.search(
            [('is_available', '=', True)],
            limit=6,
            order='rating desc, name asc',
        )

        return request.render(
            'freelance_marketplace.homepage',
            self._website_values(
                'home',
                featured_jobs=featured_jobs,
                featured_freelancers=featured_freelancers,
            ),
        )

    @http.route(
        '/jobs',
        type='http',
        auth='public',
        website=True,
        sitemap=True,
    )
    def marketplace_jobs(self, page=1, **kwargs):
        Job = request.env['freelance.job'].sudo()
        domain = self._build_jobs_domain(kwargs)
        order, sort = self._get_sort_order(
            kwargs.get('sort'),
            self._JOB_SORT_OPTIONS,
        )
        page = max(1, int(page or 1))
        total = Job.search_count(domain)
        jobs = Job.search(
            domain,
            order=order,
            limit=self._JOBS_PER_PAGE,
            offset=(page - 1) * self._JOBS_PER_PAGE,
        )
        pager = self._build_pager(
            '/jobs',
            total,
            page,
            self._JOBS_PER_PAGE,
            kwargs,
        )

        return request.render(
            'freelance_marketplace.jobs_page',
            self._website_values(
                'jobs',
                jobs=jobs,
                pager=pager,
                search_ctx=self._build_search_context(
                    kwargs,
                    self._JOB_SORT_OPTIONS,
                    'newest',
                ),
                job_sort_options=self._JOB_SORT_OPTIONS,
            ),
        )

    @http.route(
        [
            '/jobs/<model("freelance.job"):job>',
            '/jobs/<int:job_id>',
        ],
        type='http',
        auth='public',
        website=True,
        sitemap=True,
    )
    def marketplace_job_detail(self, job=None, job_id=None, **kwargs):
        if job_id and not job:
            job = request.env['freelance.job'].sudo().browse(job_id)
        job = job.sudo()
        if not job.exists() or job.state != 'open':
            return request.redirect('/jobs')

        related_jobs = job._get_website_related_jobs()
        login_url = '/web/login?%s' % urlencode({
            'redirect': job.website_url,
        })

        return request.render(
            'freelance_marketplace.job_detail_page',
            self._website_values(
                'jobs',
                job=job,
                related_jobs=related_jobs,
                login_url=login_url,
            ),
        )

    @http.route(
        '/freelancers',
        type='http',
        auth='public',
        website=True,
        sitemap=True,
    )
    def marketplace_freelancers(self, page=1, **kwargs):
        Freelancer = request.env['freelance.freelancer'].sudo()
        domain = self._build_freelancers_domain(kwargs)
        order, sort = self._get_sort_order(
            kwargs.get('sort'),
            self._FREELANCER_SORT_OPTIONS,
        )
        page = max(1, int(page or 1))
        total = Freelancer.search_count(domain)
        freelancers = Freelancer.search(
            domain,
            order=order,
            limit=self._FREELANCERS_PER_PAGE,
            offset=(page - 1) * self._FREELANCERS_PER_PAGE,
        )
        pager = self._build_pager(
            '/freelancers',
            total,
            page,
            self._FREELANCERS_PER_PAGE,
            kwargs,
        )

        return request.render(
            'freelance_marketplace.freelancers_page',
            self._website_values(
                'freelancers',
                freelancers=freelancers,
                pager=pager,
                search_ctx=self._build_search_context(
                    kwargs,
                    self._FREELANCER_SORT_OPTIONS,
                    'highest_rated',
                ),
                freelancer_sort_options=self._FREELANCER_SORT_OPTIONS,
            ),
        )

    @http.route(
        [
            '/freelancers/<model("freelance.freelancer"):freelancer>',
            '/freelancers/<int:freelancer_id>',
        ],
        type='http',
        auth='public',
        website=True,
        sitemap=True,
    )
    def marketplace_freelancer_detail(
        self,
        freelancer=None,
        freelancer_id=None,
        **kwargs,
    ):
        if freelancer_id and not freelancer:
            freelancer = request.env['freelance.freelancer'].sudo().browse(
                freelancer_id,
            )
        freelancer = freelancer.sudo()
        if not freelancer.exists():
            return request.redirect('/freelancers')

        related_freelancers = freelancer._get_website_related_freelancers()
        login_url = '/web/login?%s' % urlencode({
            'redirect': freelancer.website_url,
        })

        return request.render(
            'freelance_marketplace.freelancer_detail_page',
            self._website_values(
                'freelancers',
                freelancer=freelancer,
                related_freelancers=related_freelancers,
                login_url=login_url,
            ),
        )

    @http.route(
        '/about',
        type='http',
        auth='public',
        website=True,
        sitemap=True,
    )
    def marketplace_about(self, **kwargs):
        return request.render(
            'freelance_marketplace.about_page',
            self._website_values('about'),
        )

    @http.route(
        '/contact',
        type='http',
        auth='public',
        website=True,
        sitemap=True,
    )
    def marketplace_contact(self, **kwargs):
        return request.render(
            'freelance_marketplace.contact_page',
            self._website_values('contact'),
        )
