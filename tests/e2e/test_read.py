# coding: utf-8
"""
Tier R: read-only smoke tests. The implemented methods are accepted by the real API and return
the minimal structure each test needs. Assertions follow tests/e2e/README.md.
"""

import unittest

from backlog.base import BacklogError, BacklogForbiddenError
from tests.e2e import assertions as check
from tests.e2e.support import PROJECT_KEY, SPACE, client, requires_project, requires_space


@requires_space
class TestSpaceRead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = client()

    def test_users(self):
        users = self.api.user.list()
        check.is_list(users, what="user.list()", min_length=1, item_keys=("id",))
        user = self.api.user.get(users[0]["id"])
        check.field_equals(user, "id", users[0]["id"], what="user.get()")

    def test_projects(self):
        check.is_list(self.api.project.list(), what="project.list()", item_keys=("id", "projectKey"))

    def test_myself_and_watchings(self):
        me = self.api.user.get_myself()
        check.field_type(me, "id", int, what="user.get_myself()")
        check.is_list(self.api.watching.list(me["id"], count=1), what="watching.list()")
        check.is_count(self.api.watching.count(me["id"]), what="watching.count()")

    def test_activities(self):
        activities = self.api.activity.list(count=1)
        check.is_list(activities, what="activity.list()", item_keys=("id", "type"))
        if activities:
            activity = self.api.activity.get(activities[0]["id"])
            check.field_equals(activity, "id", activities[0]["id"], what="activity.get()")
        me = self.api.user.get_myself()
        check.is_list(self.api.activity.list_user(me["id"], count=1), what="activity.list_user()", item_keys=("id",))

    def test_recently_viewed(self):
        u = self.api.user
        check.is_list(u.list_recently_viewed_issues(count=1), what="user.list_recently_viewed_issues()", item_keys=("issue",))
        check.is_list(u.list_recently_viewed_projects(count=1), what="user.list_recently_viewed_projects()", item_keys=("project",))
        check.is_list(u.list_recently_viewed_wikis(count=1), what="user.list_recently_viewed_wikis()", item_keys=("page",))

    def test_user_icon(self):
        me = self.api.user.get_myself()
        check.field_type(self.api.user.get_icon(me["id"]), "data", bytes, what="user.get_icon()")

    def test_received_stars(self):
        me = self.api.user.get_myself()
        check.is_list(self.api.star.list_received(me["id"], count=1), what="star.list_received()", item_keys=("id",))
        check.is_count(self.api.star.count_received(me["id"]), what="star.count_received()")

    def test_notifications(self):
        check.is_list(self.api.notification.list(count=1), what="notification.list()")
        check.is_count(self.api.notification.count(resourceAlreadyRead=False), what="notification.count()")

    def test_space(self):
        check.field_equals(self.api.get_space(), "spaceKey", SPACE, what="get_space()")
        check.field_type(self.api.get_space_licence(), "active", bool, what="get_space_licence()")
        check.has_keys(self.api.get_space_notification(), "content", what="get_space_notification()")
        check.field_type(self.api.get_space_image(), "data", bytes, what="get_space_image()")

    def test_space_disk_usage(self):
        # Space administrators only: skipped with the key of a normal user.
        try:
            usage = self.api.get_space_disk_usage()
        except BacklogForbiddenError:
            self.skipTest("The API key is not a space administrator")
        check.field_type(usage, "capacity", int, what="get_space_disk_usage()")
        check.is_list(usage.get("details"), what="get_space_disk_usage()['details']", item_keys=("projectId",))

    def test_rate_limit(self):
        check.has_keys(self.api.get_rate_limit(), "rateLimit", what="get_rate_limit()")

    def test_team(self):
        # Space administrators only: skipped with the key of a normal user.
        try:
            teams = self.api.team.list(count=1)
            check.is_list(teams, what="team.list()", item_keys=("id",))
            if not teams:
                self.skipTest("The space has no teams")
            team = self.api.team.get(teams[0]["id"])
        except BacklogForbiddenError:
            self.skipTest("The API key is not a space administrator")
        check.field_equals(team, "id", teams[0]["id"], what="team.get()")
        check.is_list(team.get("members"), what="team.get()['members']", item_keys=("id",))

    def test_priorities_and_resolutions(self):
        check.is_list(self.api.priority.list(), what="priority.list()", min_length=1, item_keys=("id", "name"))
        check.is_list(self.api.resolution.list(), what="resolution.list()", min_length=1, item_keys=("id", "name"))


@requires_project
class TestProjectRead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = client()
        cls.project = cls.api.project.get(PROJECT_KEY)

    def test_project(self):
        check.field_equals(self.project, "projectKey", PROJECT_KEY, what="project.get()")
        check.field_type(self.project, "id", int, what="project.get()")

    def test_project_users(self):
        check.is_list(self.api.project.list_users(PROJECT_KEY), what="project.list_users()", min_length=1, item_keys=("id",))

    def test_issue_types(self):
        check.is_list(self.api.project.list_issue_types(PROJECT_KEY), what="project.list_issue_types()", min_length=1,
                      item_keys=("id", "name"))

    def test_statuses_and_versions(self):
        check.is_list(self.api.project.list_statuses(PROJECT_KEY), what="project.list_statuses()", min_length=1,
                      item_keys=("id", "name"))
        check.is_list(self.api.project.list_versions(PROJECT_KEY), what="project.list_versions()", item_keys=("id", "name"))

    def test_categories(self):
        check.is_list(self.api.category.list(PROJECT_KEY), what="category.list()", item_keys=("id", "name"))

    def test_custom_fields(self):
        check.is_list(self.api.custom_field.list(PROJECT_KEY), what="custom_field.list()", item_keys=("id", "typeId"))

    def test_activities(self):
        check.is_list(self.api.activity.list_project(PROJECT_KEY, count=1), what="activity.list_project()", item_keys=("id",))

    def test_issues(self):
        params = {"projectId[]": [self.project["id"]]}
        check.is_list(self.api.issue.list(count=1, **params), what="issue.list()", item_keys=("id", "issueKey"))
        check.is_count(self.api.issue.count(**params), what="issue.count()")

    def test_documents(self):
        check.is_list(self.api.document.list(projectId=self.project["id"], count=1), what="document.list()", item_keys=("id",))
        check.is_count(self.api.document.count(PROJECT_KEY), what="document.count()")

    def test_icon_and_members(self):
        check.field_type(self.api.project.get_image(PROJECT_KEY), "data", bytes, what="project.get_image()")
        check.is_list(self.api.project.list_administrators(PROJECT_KEY), what="project.list_administrators()", item_keys=("id",))
        teams = self.api.project.list_teams(PROJECT_KEY)
        check.is_list(teams, what="project.list_teams()", item_keys=("id",))
        if teams:
            check.field_type(self.api.team.get_icon(teams[0]["id"]), "data", bytes, what="team.get_icon()")

    def test_disk_usage(self):
        # Space administrators only: skipped with the key of a normal user.
        try:
            usage = self.api.project.get_disk_usage(PROJECT_KEY)
        except BacklogForbiddenError:
            self.skipTest("The API key is not a space administrator")
        check.field_equals(usage, "projectId", self.project["id"], what="project.get_disk_usage()")
        check.field_type(usage, "issue", int, what="project.get_disk_usage()")

    def test_shared_files(self):
        if not self.project.get("useFileSharing"):
            self.skipTest("File sharing is disabled in the project")
        entries = self.api.project.list_shared_files(PROJECT_KEY, count=20)
        check.is_list(entries, what="project.list_shared_files()", item_keys=("id", "type", "name"))
        files = [e for e in entries if e["type"] == "file"]
        if files:
            downloaded = self.api.project.get_shared_file(PROJECT_KEY, files[0]["id"])
            check.field_equals(downloaded, "name", files[0]["name"], what="project.get_shared_file()")
            check.field_type(downloaded, "data", bytes, what="project.get_shared_file()")

    def test_wikis(self):
        if not self.project.get("useWiki"):
            self.skipTest("Wiki is disabled in the project")
        wikis = self.api.wiki.list(PROJECT_KEY)
        check.is_list(wikis, what="wiki.list()", item_keys=("id", "name"))
        check.is_count(self.api.wiki.count(PROJECT_KEY), what="wiki.count()", expected=len(wikis))
        check.is_list(self.api.wiki.list_tags(PROJECT_KEY), what="wiki.list_tags()", item_keys=("id", "name"))
        if wikis:
            wiki_id = wikis[0]["id"]
            check.is_list(self.api.wiki.list_history(wiki_id, count=1), what="wiki.list_history()")
            check.is_list(self.api.wiki.list_stars(wiki_id), what="wiki.list_stars()")
            check.is_list(self.api.wiki.list_shared_files(wiki_id), what="wiki.list_shared_files()")

    def test_git_repositories(self):
        if not self.project.get("useGit"):
            self.skipTest("Git is disabled in the project")
        try:
            repositories = self.api.git.list_git_repositories(PROJECT_KEY)
        except BacklogError as e:
            if '"code":2' in str(e).replace(" ", ""):
                self.skipTest("Git is not available in the plan (LicenceError)")
            raise
        check.is_list(repositories, what="git.list_git_repositories()", item_keys=("id", "name"))
