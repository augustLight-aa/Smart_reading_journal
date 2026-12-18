"use strict";

const API_URL = "/api";

let token = localStorage.getItem("access_token");
let authMode = "login";
let librarySearchTimeout = null;


// ==================================================
// Вспомогательные функции
// ==================================================

function getElement(id) {
    return document.getElementById(id);
}


function createElement(tag, className = "", text = "") {
    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    if (text !== "") {
        element.textContent = text;
    }

    return element;
}


function showMessage(message, type = "success") {
    const container = getElement("message");

    container.replaceChildren();

    const alert = createElement(
        "div",
        `alert alert-${type}`,
        message
    );

    container.appendChild(alert);

    setTimeout(() => {
        if (alert.parentElement === container) {
            alert.remove();
        }
    }, 4000);
}



function createBookPlaceholder() {
    const image = createElement("img", "book-cover");

    image.src = "/static/images/img_1.png";
    image.alt = "Обложка книги отсутствует";

    return image;
}


function getStatusName(status) {
    const names = {
        want_to_read: "Хочу прочитать",
        reading: "Читаю",
        read: "Прочитано",
        paused: "На паузе"
    };

    return names[status] || status;
}


function createProgressBar(value, className = "progress-bar") {
    const progress = Math.min(
        Math.max(Number(value) || 0, 0),
        100
    );

    const container = createElement("div", "progress mb-2");
    const bar = createElement("div", className);

    bar.style.width = `${progress}%`;
    bar.setAttribute("role", "progressbar");
    bar.setAttribute("aria-valuenow", progress);
    bar.setAttribute("aria-valuemin", "0");
    bar.setAttribute("aria-valuemax", "100");

    container.appendChild(bar);

    return container;
}


// ==================================================
// Работа с API
// ==================================================

async function apiRequest(url, options = {}) {
    const headers = {
        ...(options.headers || {})
    };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    const isFormData = options.body instanceof FormData;
    const isUrlEncoded = options.body instanceof URLSearchParams;

    if (
        options.body &&
        !isFormData &&
        !isUrlEncoded &&
        !headers["Content-Type"]
    ) {
        headers["Content-Type"] = "application/json";
    }

    let response;

    try {
        response = await fetch(API_URL + url, {
            ...options,
            headers
        });
    } catch (error) {
        throw new Error(
            "Не удалось связаться с сервером. Проверь, запущен ли backend."
        );
    }

    if (response.status === 204) {
        return null;
    }

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        if (response.status === 401 && token) {
            logout(false);
        }

        const detail = data.detail;

        const message = Array.isArray(detail)
            ? detail.map(item => item.msg || "Некорректные данные").join("; ")
            : detail;

        const error = new Error(
            message || data.message || "Произошла ошибка"
        );

        error.status = response.status;

        throw error;
    }

    return data;
}


// ==================================================
// Навигация
// ==================================================

function showSection(sectionId) {
    document.querySelectorAll(".section").forEach(section => {
        section.classList.add("d-none");
    });

    const selected = getElement(sectionId);

    if (!selected) {
        return;
    }

    if (
        !token &&
        !["dashboard", "search"].includes(sectionId)
    ) {
        showAuth("login");
        return;
    }

    selected.classList.remove("d-none");

    if (sectionId === "dashboard" && token) {
        loadDashboard();
    }

    if (sectionId === "library" && token) {
        loadLibrary();
    }

    if (sectionId === "goals" && token) {
        loadGoals();
    }

    if (sectionId === "statistics" && token) {
        loadStatistics();
    }

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}


document.querySelectorAll("[data-section]").forEach(link => {
    link.addEventListener("click", event => {
        event.preventDefault();
        showSection(link.dataset.section);
    });
});


// ==================================================
// Авторизация
// ==================================================

function showAuth(mode) {
    authMode = mode;

    document.querySelectorAll(".section").forEach(section => {
        section.classList.add("d-none");
    });

    getElement("authSection").classList.remove("d-none");

    const register = mode === "register";

    getElement("username").required = register;
    getElement("email").required = register;
    getElement("loginUsername").required = true;
    getElement("password").required = true;

    getElement("authTitle").textContent = register
        ? "Регистрация"
        : "Вход";

    getElement("usernameGroup").classList.toggle(
        "d-none",
        !register
    );

    getElement("emailGroup").classList.toggle(
        "d-none",
        !register
    );

    getElement("loginUsername")
        .parentElement
        .querySelector("label")
        .textContent = register ? "Логин" : "Имя пользователя";

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}


getElement("authForm").addEventListener(
    "submit",
    async event => {
        event.preventDefault();

        let login = getElement("loginUsername").value.trim();
        const password = getElement("password").value;

        try {
            if (authMode === "register") {
                const username = getElement("username").value.trim();
                const email = getElement("email").value.trim();

                await apiRequest("/auth/register", {
                    method: "POST",
                    body: JSON.stringify({
                        username,
                        email,
                        password
                    })
                });

                login = username;

                getElement("loginUsername").value = username;

                showAuth("login");

                showMessage(
                    "Регистрация прошла успешно. Выполняем вход..."
                );
            }

            const formData = new URLSearchParams();

            formData.append("username", login);
            formData.append("password", password);

            const data = await apiRequest("/auth/login", {
                method: "POST",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded"
                },
                body: formData
            });

            token = data.access_token;

            localStorage.setItem("access_token", token);

            updateAuthInterface();

            getElement("authForm").reset();

            showMessage("Вы успешно вошли!");

            showSection("dashboard");

        } catch (error) {
            showMessage(error.message, "danger");
        }
    }
);


function updateAuthInterface() {
    getElement("authButtons").classList.toggle(
        "d-none",
        Boolean(token)
    );

    getElement("logoutButton").classList.toggle(
        "d-none",
        !token
    );
}


function logout(showNotice = true) {
    token = null;

    localStorage.removeItem("access_token");

    updateAuthInterface();

    showSection("dashboard");

    if (showNotice) {
        showMessage("Вы вышли из аккаунта.");
    }
}


// ==================================================
// Главная панель
// ==================================================

async function loadDashboard() {
    if (!token) {
        getElement("totalBooks").textContent = "0";
        getElement("completedBooks").textContent = "0";
        getElement("totalPages").textContent = "0";
        getElement("totalMinutes").textContent = "0";

        getElement("recentBooks").textContent =
            "Войдите, чтобы увидеть свою библиотеку.";

        return;
    }

    try {
        const [stats, books] = await Promise.all([
            apiRequest("/statistics/"),
            apiRequest("/library/")
        ]);

        getElement("totalBooks").textContent =
            stats.total_books ?? 0;

        getElement("completedBooks").textContent =
            stats.completed_books ?? 0;

        getElement("totalPages").textContent =
            stats.total_pages_read ?? 0;

        getElement("totalMinutes").textContent =
            stats.total_reading_minutes ?? 0;

        const container = getElement("recentBooks");

        container.replaceChildren();

        const recentBooks = books.slice(0, 3);

        if (recentBooks.length === 0) {
            container.textContent = "Пока нет добавленных книг.";
            return;
        }

        recentBooks.forEach(item => {
            const paragraph = createElement(
                "p",
                "",
                `${item.book.title} — ${item.book.author}`
            );

            container.appendChild(paragraph);
        });

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Библиотека
// ==================================================

function showAddBookForm() {
    getElement("addBookForm").classList.remove("d-none");
}


function hideAddBookForm() {
    getElement("addBookForm").classList.add("d-none");
}


async function loadLibrary() {
    if (!token) {
        return;
    }

    try {
        const search = getElement("librarySearch").value.trim();
        const status = getElement("statusFilter").value;

        const params = new URLSearchParams();

        if (search) {
            params.append("search", search);
        }

        if (status) {
            params.append("book_status", status);
        }

        const query = params.toString();

        const books = await apiRequest(
            `/library/${query ? `?${query}` : ""}`
        );

        renderBooks(books);

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


function renderBooks(books) {
    const container = getElement("bookList");

    container.replaceChildren();

    if (!Array.isArray(books) || books.length === 0) {
        container.appendChild(
            createElement(
                "div",
                "empty-message",
                "Книги не найдены."
            )
        );

        return;
    }

    books.forEach(item => {
        const book = item.book;

        const column = createElement("div", "col-md-4 col-lg-3");
        const card = createElement("div", "book-card");

        // Обложка

        if (book.cover_url) {
            const image = createElement("img", "book-cover");

            image.src = book.cover_url;
            image.alt = `Обложка: ${book.title}`;

            image.onerror = () => {
                image.replaceWith(createBookPlaceholder());
            };

            card.appendChild(image);

        } else {
            card.appendChild(createBookPlaceholder());
        }

        // Название и автор

        card.appendChild(
            createElement("h5", "", book.title)
        );

        card.appendChild(
            createElement("p", "text-muted", book.author)
        );

        // Статус книги

        const statusLabel = createElement(
            "label",
            "form-label",
            "Статус книги"
        );

        const statusSelect = createElement(
            "select",
            "form-select form-select-sm mb-2"
        );

        const statuses = [
            ["want_to_read", "Хочу прочитать"],
            ["reading", "Читаю"],
            ["read", "Прочитано"],
            ["paused", "На паузе"]
        ];

        statuses.forEach(([value, name]) => {
            const option = createElement("option", "", name);

            option.value = value;
            option.selected = item.status === value;

            statusSelect.appendChild(option);
        });

        statusSelect.addEventListener("change", async () => {
            await updateBookStatus(item.id, statusSelect.value);
        });

        card.append(statusLabel, statusSelect);

        // Прогресс чтения

        const currentPage = Number(item.current_page) || 0;
        const totalPages = Number(book.pages) || 0;

        const progress = totalPages > 0
            ? Math.min(currentPage / totalPages * 100, 100)
            : 0;

        const progressText = createElement(
            "p",
            "",
            `Прочитано: ${currentPage} из ${totalPages || "?"} страниц`
        );

        const progressBar = createProgressBar(progress);

        card.append(progressText, progressBar);

        // Кнопки действий

        const buttons = createElement(
            "div",
            "d-flex flex-wrap gap-2"
        );

        const sessionButton = createElement(
            "button",
            "btn btn-sm btn-primary",
            "Записать чтение"
        );

        sessionButton.type = "button";

        sessionButton.addEventListener("click", () => {
            addReadingSession(
                item.id,
                totalPages,
                currentPage
            );
        });

        const notesButton = createElement(
            "button",
            "btn btn-sm btn-outline-primary",
            "Заметки и цитаты"
        );

        notesButton.type = "button";

        const notesContainer = createElement(
            "div",
            "book-notes mt-3 d-none"
        );

        notesButton.addEventListener("click", async () => {
            const wasHidden = notesContainer.classList.contains("d-none");

            notesContainer.classList.toggle("d-none");

            if (wasHidden) {
                await loadBookNotes(item.id, notesContainer);
            }
        });

        const reviewButton = createElement(
            "button",
            "btn btn-sm btn-outline-primary",
            "Отзыв и оценка"
        );

        reviewButton.type = "button";

        const reviewContainer = createElement(
            "div",
            "book-notes mt-3 d-none"
        );

        reviewButton.addEventListener("click", async () => {
            const wasHidden = reviewContainer.classList.contains("d-none");

            reviewContainer.classList.toggle("d-none");

            if (wasHidden) {
                await loadBookReview(item.id, reviewContainer);
            }
        });

        const sessionsButton = createElement(
            "button",
            "btn btn-sm btn-outline-secondary",
            "История чтения"
        );

        sessionsButton.type = "button";

        const sessionsContainer = createElement(
            "div",
            "book-notes mt-3 d-none"
        );

        sessionsButton.addEventListener("click", async () => {
            const wasHidden = sessionsContainer.classList.contains("d-none");

            sessionsContainer.classList.toggle("d-none");

            if (wasHidden) {
                await loadBookSessions(item.id, sessionsContainer);
            }
        });

        const deleteButton = createElement(
            "button",
            "btn btn-sm btn-outline-danger",
            "Удалить"
        );

        deleteButton.type = "button";

        deleteButton.addEventListener("click", () => {
            deleteBook(item.id);
        });

        buttons.append(
            sessionButton,
            notesButton,
            reviewButton,
            sessionsButton,
            deleteButton
        );

        card.append(
            buttons,
            notesContainer,
            reviewContainer,
            sessionsContainer
        );

        column.appendChild(card);
        container.appendChild(column);
    });
}


async function updateBookStatus(bookId, status) {
    try {
        await apiRequest(`/library/${bookId}`, {
            method: "PATCH",
            body: JSON.stringify({
                status
            })
        });

        showMessage("Статус книги обновлён.");

        await loadLibrary();
        await loadDashboard();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Добавление книги вручную
// ==================================================

getElement("bookForm").addEventListener(
    "submit",
    async event => {
        event.preventDefault();

        const pagesValue = getElement("bookPages").value;
        const yearValue = getElement("bookYear").value;

        const book = {
            title: getElement("bookTitle").value.trim(),
            author: getElement("bookAuthor").value.trim(),
            genre: getElement("bookGenre").value.trim() || null,
            pages: pagesValue ? Number(pagesValue) : null,
            publication_year: yearValue ? Number(yearValue) : null,
            status: getElement("bookStatus").value,
            current_page: 0
        };

        if (!book.title || !book.author) {
            showMessage(
                "Укажи название книги и автора.",
                "warning"
            );

            return;
        }

        try {
            await apiRequest("/library/", {
                method: "POST",
                body: JSON.stringify(book)
            });

            showMessage("Книга добавлена!");

            event.target.reset();

            hideAddBookForm();

            await loadLibrary();
            await loadDashboard();

        } catch (error) {
            showMessage(error.message, "danger");
        }
    }
);


async function deleteBook(bookId) {
    if (!confirm("Удалить книгу из библиотеки?")) {
        return;
    }

    try {
        await apiRequest(`/library/${bookId}`, {
            method: "DELETE"
        });

        showMessage("Книга удалена.");

        await loadLibrary();
        await loadDashboard();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Сессии чтения
// ==================================================

async function addReadingSession(bookId, totalPages, currentPage) {
    const pagesInput = prompt("Сколько страниц ты прочитала?");

    if (pagesInput === null) {
        return;
    }

    const pages = Number(pagesInput.trim());

    if (!Number.isInteger(pages) || pages < 0) {
        showMessage(
            "Введи целое неотрицательное количество страниц.",
            "warning"
        );

        return;
    }

    const durationInput = prompt("Сколько минут ты читала?");

    if (durationInput === null) {
        return;
    }

    const duration = Number(durationInput.trim());

    if (!Number.isInteger(duration) || duration <= 0) {
        showMessage(
            "Введи целое положительное время чтения.",
            "warning"
        );

        return;
    }

    if (
        totalPages > 0 &&
        currentPage + pages > totalPages
    ) {
        showMessage(
            "Количество страниц превышает объём книги.",
            "warning"
        );

        return;
    }

    try {
        await apiRequest(`/reading/book/${bookId}`, {
            method: "POST",
            body: JSON.stringify({
                duration_minutes: duration,
                pages_read: pages
            })
        });

        showMessage("Сессия чтения сохранена!");

        await loadLibrary();
        await loadDashboard();
        await loadStatistics();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// Просмотр истории чтения

async function loadBookSessions(bookId, container) {
    container.replaceChildren();

    container.appendChild(
        createElement("p", "text-muted", "Загрузка истории чтения...")
    );

    try {
        const sessions = await apiRequest(
            `/reading/book/${bookId}`
        );

        renderBookSessions(bookId, sessions, container);

    } catch (error) {
        container.replaceChildren();

        container.appendChild(
            createElement("p", "text-danger", error.message)
        );
    }
}


function renderBookSessions(bookId, sessions, container) {
    container.replaceChildren();

    container.appendChild(
        createElement("h6", "mb-3", "История чтения")
    );

    if (!Array.isArray(sessions) || sessions.length === 0) {
        container.appendChild(
            createElement(
                "p",
                "text-muted",
                "Пока нет записей о чтении этой книги."
            )
        );

        return;
    }

    sessions.forEach(session => {
        const card = createElement(
            "div",
            "border rounded p-2 mb-2"
        );

        card.appendChild(
            createElement(
                "p",
                "mb-1",
                `Дата: ${session.session_date}`
            )
        );

        card.appendChild(
            createElement(
                "p",
                "mb-1",
                `Страниц прочитано: ${session.pages_read}`
            )
        );

        card.appendChild(
            createElement(
                "p",
                "mb-2",
                `Время чтения: ${session.duration_minutes} мин.`
            )
        );

        if (session.comment) {
            card.appendChild(
                createElement("p", "mb-2", session.comment)
            );
        }

        const buttons = createElement(
            "div",
            "d-flex gap-2"
        );

        const editButton = createElement(
            "button",
            "btn btn-sm btn-outline-primary",
            "Изменить"
        );

        editButton.type = "button";

        editButton.addEventListener("click", async () => {
            await editReadingSession(
                bookId,
                session,
                container
            );
        });

        const deleteButton = createElement(
            "button",
            "btn btn-sm btn-outline-danger",
            "Удалить"
        );

        deleteButton.type = "button";

        deleteButton.addEventListener("click", async () => {
            await deleteReadingSession(
                bookId,
                session.id,
                container
            );
        });

        buttons.append(editButton, deleteButton);
        card.appendChild(buttons);

        container.appendChild(card);
    });
}


async function editReadingSession(bookId, session, container) {
    const pagesInput = prompt(
        "Количество прочитанных страниц:",
        session.pages_read
    );

    if (pagesInput === null) {
        return;
    }

    const pages = Number(pagesInput.trim());

    if (!Number.isInteger(pages) || pages < 0) {
        showMessage(
            "Введи целое неотрицательное количество страниц.",
            "warning"
        );

        return;
    }

    const durationInput = prompt(
        "Время чтения в минутах:",
        session.duration_minutes
    );

    if (durationInput === null) {
        return;
    }

    const duration = Number(durationInput.trim());

    if (!Number.isInteger(duration) || duration <= 0) {
        showMessage(
            "Введи целое положительное время чтения.",
            "warning"
        );

        return;
    }

    const dateInput = prompt(
        "Дата чтения в формате ГГГГ-ММ-ДД:",
        session.session_date
    );

    if (dateInput === null) {
        return;
    }

    const commentInput = prompt(
        "Комментарий к чтению:",
        session.comment || ""
    );

    if (commentInput === null) {
        return;
    }

    try {
        await apiRequest(`/reading/${session.id}`, {
            method: "PATCH",
            body: JSON.stringify({
                pages_read: pages,
                duration_minutes: duration,
                session_date: dateInput.trim(),
                comment: commentInput.trim() || null
            })
        });

        showMessage("Сессия обновлена.");

        await loadBookSessions(bookId, container);
        await loadLibrary();
        await loadDashboard();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


async function deleteReadingSession(bookId, sessionId, container) {
    if (!confirm("Удалить эту запись о чтении?")) {
        return;
    }

    try {
        await apiRequest(`/reading/${sessionId}`, {
            method: "DELETE"
        });

        showMessage("Запись о чтении удалена.");

        await loadBookSessions(bookId, container);
        await loadLibrary();
        await loadDashboard();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Заметки и цитаты
// ==================================================

async function loadBookNotes(bookId, container) {
    container.replaceChildren();

    container.appendChild(
        createElement("p", "text-muted", "Загрузка заметок...")
    );

    try {
        const notes = await apiRequest(
            `/content/book/${bookId}/notes`
        );

        renderBookNotes(bookId, notes, container);

    } catch (error) {
        container.replaceChildren();

        container.appendChild(
            createElement("p", "text-danger", error.message)
        );
    }
}


function renderBookNotes(bookId, notes, container) {
    container.replaceChildren();

    container.appendChild(
        createElement("h6", "mb-3", "Мои заметки и цитаты")
    );

    if (!Array.isArray(notes)) {
        notes = notes.results || notes.notes || [];
    }

    if (notes.length === 0) {
        container.appendChild(
            createElement(
                "p",
                "text-muted",
                "Пока нет заметок. Добавь первую запись!"
            )
        );
    }

    notes.forEach(note => {
        const noteCard = createElement(
            "div",
            "border rounded p-2 mb-2"
        );

        noteCard.appendChild(
            createElement(
                "small",
                "text-muted d-block mb-1",
                note.note_type === "quote" ? "Цитата" : "Моя мысль"
            )
        );

        const content = createElement("p", "mb-2", note.content);
        content.style.whiteSpace = "pre-wrap";

        const deleteButton = createElement(
            "button",
            "btn btn-sm btn-outline-danger",
            "Удалить"
        );

        deleteButton.type = "button";

        deleteButton.addEventListener("click", async () => {
            await deleteNote(note.id, bookId, container);
        });

        noteCard.append(content, deleteButton);
        container.appendChild(noteCard);
    });

    // Форма добавления заметки

    const form = createElement("form", "mt-3");

    const typeLabel = createElement(
        "label",
        "form-label",
        "Тип записи"
    );

    const typeSelect = createElement(
        "select",
        "form-select mb-2"
    );

    typeSelect.required = true;

    [
        ["thought", "Моя мысль"],
        ["quote", "Цитата"]
    ].forEach(([value, label]) => {
        const option = createElement("option", "", label);

        option.value = value;

        typeSelect.appendChild(option);
    });

    const contentLabel = createElement(
        "label",
        "form-label",
        "Текст заметки"
    );

    const textarea = createElement(
        "textarea",
        "form-control mb-2"
    );

    textarea.placeholder =
        "Напиши свою мысль или сохрани понравившуюся цитату...";

    textarea.rows = 3;
    textarea.maxLength = 10000;
    textarea.required = true;

    const submitButton = createElement(
        "button",
        "btn btn-primary btn-sm",
        "Добавить запись"
    );

    submitButton.type = "submit";

    form.append(
        typeLabel,
        typeSelect,
        contentLabel,
        textarea,
        submitButton
    );

    form.addEventListener("submit", async event => {
        event.preventDefault();

        const content = textarea.value.trim();

        if (!content) {
            showMessage("Напиши текст заметки.", "warning");
            return;
        }

        submitButton.disabled = true;

        try {
            await apiRequest(`/content/book/${bookId}/notes`, {
                method: "POST",
                body: JSON.stringify({
                    note_type: typeSelect.value,
                    content
                })
            });

            showMessage("Запись успешно добавлена!");

            await loadBookNotes(bookId, container);

        } catch (error) {
            showMessage(error.message, "danger");
            submitButton.disabled = false;
        }
    });

    container.appendChild(form);
}


async function deleteNote(noteId, bookId, container) {
    if (!confirm("Удалить эту заметку?")) {
        return;
    }

    try {
        await apiRequest(`/content/notes/${noteId}`, {
            method: "DELETE"
        });

        showMessage("Запись удалена.");

        await loadBookNotes(bookId, container);

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Отзывы и оценки книг
// ==================================================

async function loadBookReview(bookId, container) {
    container.replaceChildren();

    container.appendChild(
        createElement("p", "text-muted", "Загрузка отзыва...")
    );

    try {
        const review = await apiRequest(
            `/content/book/${bookId}/review`
        );

        renderBookReview(bookId, review, container);

    } catch (error) {
        if (error.status === 404) {
            renderBookReviewForm(bookId, null, container);
            return;
        }

        container.replaceChildren();

        container.appendChild(
            createElement("p", "text-danger", error.message)
        );
    }
}


function renderBookReview(bookId, review, container) {
    container.replaceChildren();

    container.appendChild(
        createElement("h6", "mb-3", "Мой отзыв о книге")
    );

    if (!review) {
        renderBookReviewForm(bookId, null, container);
        return;
    }

    const rating = createElement(
        "p",
        "mb-2",
        `Моя оценка: ${review.rating} из 5 ⭐`
    );

    const reviewText = createElement(
        "p",
        "mb-2",
        review.review_text || "Текст отзыва не добавлен."
    );

    reviewText.style.whiteSpace = "pre-wrap";

    container.append(rating, reviewText);

    const buttons = createElement(
        "div",
        "d-flex gap-2"
    );

    const editButton = createElement(
        "button",
        "btn btn-sm btn-outline-primary",
        "Изменить отзыв"
    );

    editButton.type = "button";

    editButton.addEventListener("click", () => {
        renderBookReviewForm(bookId, review, container);
    });

    const deleteButton = createElement(
        "button",
        "btn btn-sm btn-outline-danger",
        "Удалить отзыв"
    );

    deleteButton.type = "button";

    deleteButton.addEventListener("click", async () => {
        await deleteBookReview(bookId, container);
    });

    buttons.append(editButton, deleteButton);
    container.appendChild(buttons);
}


function renderBookReviewForm(bookId, review, container) {
    container.replaceChildren();

    container.appendChild(
        createElement(
            "h6",
            "mb-3",
            review ? "Редактировать отзыв" : "Добавить отзыв"
        )
    );

    const form = createElement("form");

    const ratingLabel = createElement(
        "label",
        "form-label",
        "Оценка книги"
    );

    const ratingSelect = createElement(
        "select",
        "form-select mb-3"
    );

    ratingSelect.required = true;

    [1, 2, 3, 4, 5].forEach(value => {
        const option = createElement(
            "option",
            "",
            `${value} из 5`
        );

        option.value = value;
        option.selected = review
            ? review.rating === value
            : value === 5;

        ratingSelect.appendChild(option);
    });

    const textLabel = createElement(
        "label",
        "form-label",
        "Текст отзыва"
    );

    const textarea = createElement(
        "textarea",
        "form-control mb-3"
    );

    textarea.rows = 4;
    textarea.maxLength = 10000;
    textarea.placeholder = "Поделись впечатлениями о книге...";
    textarea.value = review?.review_text || "";

    const submitButton = createElement(
        "button",
        "btn btn-primary btn-sm",
        review ? "Сохранить изменения" : "Добавить отзыв"
    );

    submitButton.type = "submit";

    form.append(
        ratingLabel,
        ratingSelect,
        textLabel,
        textarea,
        submitButton
    );

    form.addEventListener("submit", async event => {
        event.preventDefault();

        const payload = {
            rating: Number(ratingSelect.value),
            review_text: textarea.value.trim() || null
        };

        submitButton.disabled = true;

        try {
            await apiRequest(
                `/content/book/${bookId}/review`,
                {
                    method: review ? "PATCH" : "POST",
                    body: JSON.stringify(payload)
                }
            );

            showMessage(
                review
                    ? "Отзыв обновлён."
                    : "Отзыв добавлен!"
            );

            await loadBookReview(bookId, container);

            await loadStatistics();

        } catch (error) {
            showMessage(error.message, "danger");
            submitButton.disabled = false;
        }
    });

    container.appendChild(form);
}


async function deleteBookReview(bookId, container) {
    if (!confirm("Удалить отзыв об этой книге?")) {
        return;
    }

    try {
        await apiRequest(
            `/content/book/${bookId}/review`,
            {
                method: "DELETE"
            }
        );

        showMessage("Отзыв удалён.");

        await loadBookReview(bookId, container);
        await loadStatistics();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Поиск через Open Library
// ==================================================

getElement("externalSearchForm").addEventListener(
    "submit",
    async event => {
        event.preventDefault();

        const title = getElement("externalTitle").value.trim();
        const author = getElement("externalAuthor").value.trim();

        if (!title && !author) {
            showMessage(
                "Введи название книги или автора.",
                "warning"
            );

            return;
        }

        const params = new URLSearchParams();

        if (title) {
            params.append("title", title);
        }

        if (author) {
            params.append("author", author);
        }

        try {
            const data = await apiRequest(
                `/open-library/search?${params.toString()}`
            );

            renderExternalBooks(data.results || []);

        } catch (error) {
            showMessage(error.message, "danger");
        }
    }
);


function renderExternalBooks(books) {
    const container = getElement("externalResults");

    container.replaceChildren();

    if (!Array.isArray(books) || books.length === 0) {
        container.textContent = "Ничего не найдено.";
        return;
    }

    books.forEach(book => {
        const column = createElement("div", "col-md-4 col-lg-3");
        const card = createElement("div", "book-card");

        if (book.cover_url) {
            const image = createElement("img", "book-cover");

            image.src = book.cover_url;
            image.alt = `Обложка: ${book.title}`;

            image.onerror = () => {
                image.replaceWith(createBookPlaceholder());
            };

            card.appendChild(image);

        } else {
            card.appendChild(createBookPlaceholder());
        }

        card.appendChild(
            createElement("h5", "", book.title)
        );

        card.appendChild(
            createElement("p", "", book.author)
        );

        card.appendChild(
            createElement(
                "p",
                "text-muted",
                book.publication_year || "Год неизвестен"
            )
        );

        if (book.genre) {
            card.appendChild(
                createElement("p", "", `Жанр: ${book.genre}`)
            );
        }

        if (book.pages) {
            card.appendChild(
                createElement("p", "", `Страниц: ${book.pages}`)
            );
        }

        const button = createElement(
            "button",
            "btn btn-primary btn-sm",
            "Добавить в библиотеку"
        );

        button.type = "button";

        button.addEventListener("click", () => {
            addExternalBook(book);
        });

        card.appendChild(button);

        column.appendChild(card);
        container.appendChild(column);
    });
}


async function addExternalBook(book) {
    if (!token) {
        showAuth("login");

        showMessage(
            "Войди, чтобы добавлять книги.",
            "warning"
        );

        return;
    }

    try {
        await apiRequest("/library/", {
            method: "POST",
            body: JSON.stringify({
                title: book.title,
                author: book.author,
                genre: book.genre,
                pages: book.pages,
                publication_year: book.publication_year,
                language: book.language,
                cover_url: book.cover_url,
                open_library_key: book.open_library_key,
                status: "want_to_read",
                current_page: 0
            })
        });

        showMessage("Книга добавлена в твою библиотеку!");

        await loadLibrary();
        await loadDashboard();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Читательские цели
// ==================================================

getElement("goalForm").addEventListener(
    "submit",
    async event => {
        event.preventDefault();

        const goal = {
            title: getElement("goalTitle").value.trim(),
            period: "custom",
            target_books: Number(getElement("goalBooks").value),
            target_pages: Number(getElement("goalPages").value),
            start_date: getElement("goalStart").value,
            end_date: getElement("goalEnd").value
        };

        try {
            await apiRequest("/goals/", {
                method: "POST",
                body: JSON.stringify(goal)
            });

            showMessage("Цель создана!");

            event.target.reset();

            await loadGoals();

        } catch (error) {
            showMessage(error.message, "danger");
        }
    }
);


async function loadGoals() {
    try {
        const goals = await apiRequest("/goals/");
        const container = getElement("goalList");

        container.replaceChildren();

        if (!Array.isArray(goals) || goals.length === 0) {
            container.textContent = "Пока нет созданных целей.";
            return;
        }

        goals.forEach(goal => {
            const column = createElement("div", "col-md-6");
            const card = createElement("div", "goal-card");

            card.appendChild(
                createElement("h5", "", goal.title)
            );

            card.appendChild(
                createElement(
                    "p",
                    "",
                    `${goal.start_date} — ${goal.end_date}`
                )
            );

            card.appendChild(
                createElement(
                    "p",
                    "",
                    `Книги: ${goal.completed_books}/${goal.target_books}`
                )
            );

            card.appendChild(
                createElement(
                    "p",
                    "",
                    `Страницы: ${goal.pages_read}/${goal.target_pages}`
                )
            );

            card.appendChild(
                createElement(
                    "p",
                    "",
                    `Выполнение цели по книгам: ${goal.books_progress ?? 0}%`
                )
            );

            card.appendChild(
                createProgressBar(goal.books_progress)
            );

            card.appendChild(
                createElement(
                    "p",
                    "",
                    `Выполнение цели по страницам: ${goal.pages_progress ?? 0}%`
                )
            );

            card.appendChild(
                createProgressBar(goal.pages_progress)
            );

            const deleteButton = createElement(
                "button",
                "btn btn-outline-danger btn-sm",
                "Удалить цель"
            );

            deleteButton.type = "button";

            deleteButton.addEventListener("click", async () => {
                await deleteGoal(goal.id);
            });

            card.appendChild(deleteButton);

            column.appendChild(card);
            container.appendChild(column);
        });

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


async function deleteGoal(goalId) {
    if (!confirm("Удалить эту цель?")) {
        return;
    }

    try {
        await apiRequest(`/goals/${goalId}`, {
            method: "DELETE"
        });

        showMessage("Цель удалена.");

        await loadGoals();

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


// ==================================================
// Статистика
// ==================================================

async function loadStatistics() {
    try {
        const stats = await apiRequest("/statistics/");

        renderStatistics(stats);

    } catch (error) {
        showMessage(error.message, "danger");
    }
}


function renderStatistics(stats) {
    const container = getElement("statisticsContent");

    container.replaceChildren();

    // Основные показатели

    const cardsContainer = createElement(
        "div",
        "statistics-grid"
    );

    const cards = [
        {
            title: "Всего книг",
            value: stats.total_books ?? 0,
            description: "В личной библиотеке"
        },
        {
            title: "Прочитано",
            value: stats.completed_books ?? 0,
            description: "Завершённые книги"
        },
        {
            title: "Прочитано страниц",
            value: stats.total_pages_read ?? 0,
            description: "За всё время"
        },
        {
            title: "Время чтения",
            value: `${stats.total_reading_minutes ?? 0} мин.`,
            description: "Общее время"
        }
    ];

    cards.forEach(item => {
        const card = createElement("div", "statistics-card");

        card.appendChild(
            createElement("h6", "", item.title)
        );

        card.appendChild(
            createElement("p", "stat-number", item.value)
        );

        card.appendChild(
            createElement("p", "stat-description", item.description)
        );

        cardsContainer.appendChild(card);
    });

    container.appendChild(cardsContainer);

    // Средняя оценка

    const ratingPanel = createElement(
        "div",
        "statistics-panel"
    );

    ratingPanel.appendChild(
        createElement(
            "h4",
            "",
            "Мои впечатления о книгах"
        )
    );

    const ratingText = stats.average_rating != null
        ? `Средняя оценка книг: ${Number(stats.average_rating).toFixed(1)} из 5`
        : "Пока нет оценок. Добавляй оценки прочитанным книгам!";

    ratingPanel.appendChild(
        createElement("p", "", ratingText)
    );

    container.appendChild(ratingPanel);

    // Статусы книг

    renderStatusChart(stats, container);

    // Жанры

    renderGenreChart(stats.genres || [], container);

    // Активность по месяцам

    renderActivityChart(
        stats.monthly_activity || [],
        container
    );
}


function renderStatusChart(stats, container) {
    const panel = createElement(
        "div",
        "statistics-panel"
    );

    panel.appendChild(
        createElement("h4", "", "Моя библиотека")
    );

    const statuses = [
        {
            name: "Хочу прочитать",
            value: stats.want_to_read ?? 0,
            color: "accent"
        },
        {
            name: "Читаю",
            value: stats.currently_reading ?? 0,
            color: ""
        },
        {
            name: "Прочитано",
            value: stats.completed_books ?? 0,
            color: "sage"
        },
        {
            name: "На паузе",
            value: stats.paused ?? 0,
            color: "accent"
        }
    ];

    const total = Number(stats.total_books) || 0;

    statuses.forEach(status => {
        const percentage = total > 0
            ? status.value / total * 100
            : 0;

        const row = createElement(
            "div",
            "statistics-row"
        );

        const header = createElement(
            "div",
            "statistics-row-header"
        );

        header.append(
            createElement("span", "", status.name),
            createElement(
                "span",
                "",
                `${status.value} (${Math.round(percentage)}%)`
            )
        );

        const track = createElement(
            "div",
            "statistics-track"
        );

        const fill = createElement(
            "div",
            `statistics-fill ${status.color}`
        );

        fill.style.width = `${percentage}%`;

        track.appendChild(fill);
        row.append(header, track);
        panel.appendChild(row);
    });

    container.appendChild(panel);
}


function renderGenreChart(genres, container) {
    const panel = createElement(
        "div",
        "statistics-panel"
    );

    panel.appendChild(
        createElement("h4", "", "Любимые жанры")
    );

    if (!Array.isArray(genres) || genres.length === 0) {
        panel.appendChild(
            createElement(
                "p",
                "statistics-empty",
                "Пока нет данных о жанрах."
            )
        );

        container.appendChild(panel);
        return;
    }

    const maxBooks = Math.max(
        ...genres.map(genre => Number(genre.books_count) || 0),
        1
    );

    genres.forEach(genre => {
        const count = Number(genre.books_count) || 0;
        const percentage = count / maxBooks * 100;

        const row = createElement(
            "div",
            "statistics-row"
        );

        const header = createElement(
            "div",
            "statistics-row-header"
        );

        header.append(
            createElement(
                "span",
                "",
                genre.genre || "Не указан"
            ),
            createElement("span", "", count)
        );

        const track = createElement(
            "div",
            "statistics-track"
        );

        const fill = createElement(
            "div",
            "statistics-fill sage"
        );

        fill.style.width = `${percentage}%`;

        track.appendChild(fill);
        row.append(header, track);
        panel.appendChild(row);
    });

    container.appendChild(panel);
}


function renderActivityChart(months, container) {
    const panel = createElement(
        "div",
        "statistics-panel"
    );

    panel.appendChild(
        createElement("h4", "", "Активность чтения")
    );

    panel.appendChild(
        createElement(
            "p",
            "text-muted",
            "Количество прочитанных страниц по месяцам"
        )
    );

    if (!Array.isArray(months) || months.length === 0) {
        panel.appendChild(
            createElement(
                "p",
                "statistics-empty",
                "Пока нет данных о чтении."
            )
        );

        container.appendChild(panel);
        return;
    }

    const chart = createElement(
        "div",
        "activity-chart"
    );

    const maxPages = Math.max(
        ...months.map(month => Number(month.pages_read) || 0),
        1
    );

    const monthNames = [
        "Янв", "Фев", "Мар", "Апр",
        "Май", "Июн", "Июл", "Авг",
        "Сен", "Окт", "Ноя", "Дек"
    ];

    months.forEach(month => {
        const pages = Number(month.pages_read) || 0;

        const column = createElement(
            "div",
            "activity-column"
        );

        column.appendChild(
            createElement("span", "activity-value", pages)
        );

        const bar = createElement(
            "div",
            "activity-bar"
        );

        const height = pages > 0
            ? Math.max(pages / maxPages * 150, 5)
            : 3;

        bar.style.height = `${height}px`;

        const minutes = Number(month.reading_minutes) || 0;

        bar.title = `${pages} страниц, ${minutes} минут`;

        const monthNumber = Number(
            String(month.month).split("-")[1]
        );

        column.append(
            bar,
            createElement(
                "span",
                "activity-month",
                monthNames[monthNumber - 1] || month.month
            )
        );

        chart.appendChild(column);
    });

    panel.appendChild(chart);
    container.appendChild(panel);
}


// ==================================================
// Фильтрация библиотеки
// ==================================================

getElement("librarySearch").addEventListener(
    "input",
    () => {
        clearTimeout(librarySearchTimeout);

        librarySearchTimeout = setTimeout(() => {
            if (token) {
                loadLibrary();
            }
        }, 350);
    }
);


getElement("statusFilter").addEventListener(
    "change",
    () => {
        if (token) {
            loadLibrary();
        }
    }
);


// ==================================================
// Запуск приложения
// ==================================================

updateAuthInterface();

showSection("dashboard");