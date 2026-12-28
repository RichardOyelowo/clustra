import { requireAuth } from "./auth.js";
import { renderSidebar } from "./sidebar.js";
import { getOrg, getTeams, getProjects, getUser, getUserInfo, getOrgRole } from "./services.js";
import API from "./api.js";

await requireAuth();

const params = new URLSearchParams(window.location.search);
const orgId = params.get("org_id");

let currentOrg = null;
let currentUser = null;
let currentTeam = null;
let currentProject = null;
let allTeams = [];
let allProjects = [];
let allTasks = [];

async function init() {
    const [org, teams, user] = await Promise.all([
        getOrg(orgId),
        getTeams(orgId),
        getUser(),
    ]);

    if (!org) {
        console.error("failed to load org");
        return;
    }

    currentOrg = org;
    allTeams = teams;
    currentUser = user;
    currentTeam = teams[0] ?? null;

    document.getElementById("breadcrumb_org_link").href =
        `/org.html?org_id=${orgId}`;
    document.getElementById("breadcrumb_org_link").textContent =
        currentOrg.name;

    if (currentTeam) {
        allProjects = await getProjects(orgId, currentTeam.id);
        currentProject = allProjects[0] ?? null;

        document.getElementById("breadcrumb_team_link").href =
            `/teams.html?org_id=${orgId}&team_id=${currentTeam.id}`;
        document.getElementById("breadcrumb_team_link").textContent =
            currentTeam.name;

        if (currentProject) {
            document.getElementById("breadcrumb_project_link").href =
                `/projects.html?org_id=${orgId}&team_id=${currentTeam.id}&proj_id=${currentProject.id}`;
            document.getElementById("breadcrumb_project_link").textContent =
                currentProject.name;
        } else {
            document.getElementById("breadcrumb_project_link").href =
                `/projects.html?org_id=${orgId}&team_id=${currentTeam.id}`;
        }
    }

    renderSidebar({
        orgId,
        orgName: currentOrg.name,
        teamId: currentTeam?.id ?? null,
        projectId: currentProject?.id ?? null,
        activePage: "tasks",
        counts: {
            teams: allTeams.length,
            projects: allProjects.length,
            tasks: null,
            milestones: null,
        },
        user: {
            initial: currentUser.full_name.charAt(0).toUpperCase(),
            name: currentUser.full_name,
            role: await getOrgRole(orgId, currentUser.id),
        },
    });

    await loadTasks();
}

async function loadTasks() {
    const tasksRes = await API.get(
        `/orgs/${orgId}/teams/${currentTeam.id}/projects/${currentProject.id}/tasks`,
    );
    allTasks = tasksRes.ok ? await tasksRes.json() : [];

    await renderTable(allTasks);
}

async function renderTable(tasks) {
    const tbody = document.getElementById("tasks_tbody");

    if (tasks.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" class="empty_state">No tasks yet.</td></tr>`;
        return;
    }

    const rows = await Promise.all(
        tasks.map(async (task) => {
            const assignee = task.assignee_id
                ? await getUserInfo(task.assignee_id)
                : null;

            return `
                <tr data-task-id="${task.id}">
                    <td class="task_id_cell">CLU-${task.id.slice(0, 4)}</td>
                    <td class="task_title_cell">${task.name}</td>
                    <td><span class="status_badge status_${task.status}">${task.status}</span></td>
                    <td><span class="priority_badge priority_${task.priority}"><span class="priority_dot"></span>${task.priority}</span></td>
                    <td class="due_cell">${
                        task.due_date
                            ? new Date(task.due_date).toLocaleDateString()
                            : "—"
                    }</td>
                    <td class="assignee_cell">${
                        assignee ? assignee.full_name : "—"
                    }</td>
                    <td><button class="action_btn" data-delete-id="${task.id}">Delete</button></td>
                </tr>
            `;
        }),
    );

    tbody.innerHTML = rows.join("");

    tbody.querySelectorAll("[data-delete-id]").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const taskId = btn.dataset.deleteId;
            const res = await API.delete(
                `/orgs/${orgId}/teams/${currentTeam.id}/projects/${currentProject.id}/tasks/${taskId}`,
            );
            if (!res?.ok) return;
            await loadTasks();
        });
    });
}

// ── filters ──
document
    .getElementById("filter_status")
    .addEventListener("change", applyFilters);
document
    .getElementById("filter_priority")
    .addEventListener("change", applyFilters);

async function applyFilters() {
    const statusFilter = document.getElementById("filter_status").value;
    const priorityFilter = document.getElementById("filter_priority").value;

    let filtered = allTasks;

    if (filtered.length > 0) {
        if (statusFilter)
            filtered = filtered.filter((t) => t.status === statusFilter);
        if (priorityFilter)
            filtered = filtered.filter((t) => t.priority === priorityFilter);
    }

   await renderTable(filtered);
}

// ── new task modal ──
const newTaskModal = document.getElementById("new_task_modal");
const newTaskForm = document.getElementById("new_task_form");

document.getElementById("new_task_btn").addEventListener("click", () => {
    newTaskModal.classList.remove("hidden");
});
document.getElementById("cancel_task_btn").addEventListener("click", () => {
    newTaskModal.classList.add("hidden");
});

newTaskForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const formData = new FormData(newTaskForm);

    const payload = {
        name: formData.get("title"),
        desc: formData.get("desc") || null,
        priority: formData.get("priority"),
        due_date: formData.get("due_date") || null,
    };

    const taskRes = await API.post(
        `/orgs/${orgId}/teams/${currentTeam.id}/projects/${currentProject.id}/tasks`,
        payload,
    );

    if (taskRes.ok) {
        newTaskModal.classList.add("hidden");
        newTaskForm.reset();
        await loadTasks();
    }
});

init();
