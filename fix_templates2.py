# -*- coding: utf-8 -*-
"""Fix edit_profile.html broken endfor tag and admin/providers.html == spacing."""

import os

fixes = {
    r'templates/user/edit_profile.html': """\
{% extends 'base.html' %}
{% block title %}Edit Profile - AppointEase{% endblock %}
{% block content %}
<div class="dashboard-layout">
  <aside class="sidebar">
    <div class="sidebar-section">
      <div class="sidebar-title">My Account</div>
      <ul class="sidebar-nav">
        <li><a href="{% url 'accounts:user_dashboard' %}"><span class="icon">\U0001f4ca</span> Dashboard</a></li>
        <li><a href="{% url 'appointments:browse_providers' %}"><span class="icon">\U0001f50d</span> Find Providers</a></li>
        <li><a href="{% url 'appointments:my_appointments' %}"><span class="icon">\U0001f4c5</span> My Bookings</a></li>
        <li><a href="{% url 'accounts:edit_profile' %}" class="active"><span class="icon">\U0001f464</span> Edit Profile</a></li>
        <li><a href="{% url 'accounts:logout' %}" style="color:#fca5a5;"><span class="icon">\U0001f6aa</span> Logout</a></li>
      </ul>
    </div>
  </aside>
  <div class="main-content">
    <div class="page-header"><h1>\U0001f464 Edit Profile</h1></div>
    <div class="card" style="max-width:520px;">
      <form method="post" enctype="multipart/form-data">
        {% csrf_token %}
        {% for field in form %}
        <div class="form-group">
          <label class="form-label">{{ field.label }}</label>
          {{ field }}
          {% for err in field.errors %}<div class="invalid-feedback" style="display:block;">{{ err }}</div>{% endfor %}
        </div>
        {% endfor %}
        <div class="flex gap-1 mt-3">
          <button type="submit" class="btn btn-primary"><i class="fas fa-save"></i> Save Changes</button>
          <a href="{% url 'accounts:user_dashboard' %}" class="btn btn-secondary">Cancel</a>
        </div>
      </form>
    </div>
  </div>
</div>
{% endblock %}
""",
    r'templates/admin/providers.html': """\
{% extends 'base.html' %}
{% block title %}Manage Providers - Admin{% endblock %}
{% block content %}
<div class="dashboard-layout">
  <aside class="sidebar">
    <div class="sidebar-section">
      <div class="sidebar-title">Admin Panel</div>
      <ul class="sidebar-nav">
        <li><a href="{% url 'accounts:admin_dashboard' %}"><span class="icon">\U0001f4ca</span> Dashboard</a></li>
        <li><a href="{% url 'accounts:admin_users' %}"><span class="icon">\U0001f465</span> Manage Users</a></li>
        <li><a href="{% url 'accounts:admin_providers' %}" class="active"><span class="icon">\U0001f3e5</span> Manage Providers</a></li>
        <li><a href="{% url 'accounts:admin_categories' %}"><span class="icon">\U0001f4c1</span> Categories</a></li>
        <li><a href="{% url 'accounts:admin_all_appointments' %}"><span class="icon">\U0001f4c5</span> All Appointments</a></li>
        <li><a href="{% url 'accounts:logout' %}" style="color:#fca5a5;"><span class="icon">\U0001f6aa</span> Logout</a></li>
      </ul>
    </div>
  </aside>
  <div class="main-content">
    <div class="page-header"><h1>\U0001f3e5 Manage Providers</h1></div>
    <form method="get" class="search-bar">
      <input type="text" name="search" class="form-control" placeholder="Search providers..." value="{{ search }}">
      <select name="status" class="form-control" style="max-width:160px;">
        <option value="">All Status</option>
        <option value="PENDING" {% if status_filter == 'PENDING' %}selected{% endif %}>Pending</option>
        <option value="APPROVED" {% if status_filter == 'APPROVED' %}selected{% endif %}>Approved</option>
        <option value="REJECTED" {% if status_filter == 'REJECTED' %}selected{% endif %}>Rejected</option>
      </select>
      <button type="submit" class="btn btn-primary"><i class="fas fa-search"></i> Filter</button>
    </form>
    <div class="table-container">
      <table>
        <thead><tr><th>Provider</th><th>Category</th><th>Experience</th><th>Qualification</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>
          {% for profile in providers %}
          <tr>
            <td>
              <div class="fw-bold">{{ profile.user.username }}</div>
              <div class="fs-sm text-muted">{{ profile.user.email }}</div>
            </td>
            <td>{{ profile.service_category.name|default:"N/A" }}</td>
            <td>{{ profile.experience }} yrs</td>
            <td>{{ profile.qualification|truncatewords:5 }}</td>
            <td><span class="badge badge-{{ profile.verification_status|lower }}">{{ profile.verification_status }}</span></td>
            <td>
              <form method="post" action="{% url 'accounts:admin_verify_provider' profile.id %}" style="display:inline;">
                {% csrf_token %}
                {% if profile.verification_status != 'APPROVED' %}
                <button type="submit" name="action" value="approve" class="btn btn-success btn-sm">\u2713 Approve</button>
                {% endif %}
                {% if profile.verification_status != 'REJECTED' %}
                <button type="submit" name="action" value="reject" class="btn btn-danger btn-sm">\u2717 Reject</button>
                {% endif %}
              </form>
            </td>
          </tr>
          {% empty %}
          <tr><td colspan="6" class="text-center text-muted">No providers found.</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
    {% if providers.has_other_pages %}
    <div class="pagination">
      {% if providers.has_previous %}<a href="?page={{ providers.previous_page_number }}&amp;search={{ search }}&amp;status={{ status_filter }}">&#171; Prev</a>{% endif %}
      <span class="current">Page {{ providers.number }} of {{ providers.paginator.num_pages }}</span>
      {% if providers.has_next %}<a href="?page={{ providers.next_page_number }}&amp;search={{ search }}&amp;status={{ status_filter }}">Next &#187;</a>{% endif %}
    </div>
    {% endif %}
  </div>
</div>
{% endblock %}
""",
}

for path, content in fixes.items():
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Fixed: {path}")

print("All done.")
