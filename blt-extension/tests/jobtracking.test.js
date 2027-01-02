
const fs = require('fs');
const path = require('path');

describe('Job tracking dashboard', () => {
    let applications;

    function loadDashboard(initialApplications = []) {
        jest.resetModules();

        applications = [...initialApplications];

        const html = fs.readFileSync(
            path.join(__dirname, '../jobtracking.html'),
            'utf8'
        );

        document.body.innerHTML = html.match(
            /<body[^>]*>([\s\S]*)<\/body>/i
        )[1];

        // Defer only the first storage callback until the dashboard
        // has finished initializing its variables.
        let deferFirstGet = true;
        let firstGetCallback;

        chrome.storage.local.get.mockImplementation((keys, callback) => {
            if (deferFirstGet) {
                deferFirstGet = false;
                firstGetCallback = callback;
                return;
            }

            callback({ jobApplications: [...applications] });
        });

        chrome.storage.local.set.mockImplementation((data, callback) => {
            applications = [...data.jobApplications];

            if (callback) {
                callback();
            }
        });

        // Capture and remove the DOMContentLoaded listener after
        // dispatching it, so listeners don't accumulate between tests.
        let readyListener;
        const originalAddEventListener =
            document.addEventListener.bind(document);

        const addEventListenerSpy = jest.spyOn(
            document,
            'addEventListener'
        ).mockImplementation((type, listener, options) => {
            if (type === 'DOMContentLoaded') {
                readyListener = listener;
            }

            return originalAddEventListener(type, listener, options);
        });

        require('../jobtracking.js');

        document.dispatchEvent(new Event('DOMContentLoaded'));

        if (readyListener) {
            document.removeEventListener(
                'DOMContentLoaded',
                readyListener
            );
        }

        addEventListenerSpy.mockRestore();

        // Run the initial storage callback after initialization.
        firstGetCallback({ jobApplications: [...applications] });
    }

    function fillApplication() {
        document.getElementById('company').value = 'OpenAI';
        document.getElementById('position').value = 'Software Intern';
        document.getElementById('jobUrl').value =
            'https://example.com/job';
        document.getElementById('platform').value = 'LinkedIn';
        document.getElementById('status').value = 'Applied';
        document.getElementById('appliedDate').value = '2026-11-07';
    }

    test('loads the real dashboard and initializes the application table', () => {
        loadDashboard();

        expect(document.getElementById('applicationsTable')).not.toBeNull();
        expect(document.getElementById('addApplicationForm')).not.toBeNull();
        expect(document.getElementById('pageInfo').textContent).toBe(
            'Page 1 of 0'
        );

        expect(chrome.storage.local.get).toHaveBeenCalledWith(
            'jobApplications',
            expect.any(Function)
        );
    });

    test('opens the add application modal', () => {
        loadDashboard();

        document.getElementById('addNewBtn').click();

        expect(document.getElementById('addModal').style.display).toBe('block');
        expect(
            document.querySelector('.modal-header h2').textContent
        ).toBe('Add New Application');

        expect(
            document.getElementById('addApplicationForm').dataset.updating
        ).toBe('false');
    });

    test('saves a new application through the form', () => {
        loadDashboard();

        document.getElementById('addNewBtn').click();
        fillApplication();

        document.getElementById('addApplicationForm').dispatchEvent(
            new Event('submit', { bubbles: true, cancelable: true })
        );

        expect(applications).toHaveLength(1);
        expect(applications[0]).toMatchObject({
            company: 'OpenAI',
            position: 'Software Intern',
            jobUrl: 'https://example.com/job',
            platform: 'LinkedIn',
            status: 'Applied',
            appliedDate: '2026-11-07'
        });

        expect(
            document.querySelector('#applicationsBody').textContent
        ).toContain('OpenAI');

        expect(document.getElementById('addModal').style.display).toBe('none');
    });

    test('loads existing applications into the table', () => {
        loadDashboard([{
            company: 'Example Corp',
            position: 'Developer',
            jobUrl: 'https://example.com',
            platform: 'Indeed',
            status: 'Pending',
            appliedDate: '2026-11-01'
        }]);

        expect(
            document.querySelector('#applicationsBody').textContent
        ).toContain('Example Corp');

        expect(
            document.querySelector('#applicationsBody').textContent
        ).toContain('Developer');
    });

    test('toggles the dashboard theme and saves the preference', () => {
        loadDashboard();

        document.getElementById('themeToggle').click();

        expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
        expect(localStorage.setItem).toHaveBeenCalledWith('theme', 'dark');

        document.getElementById('themeToggle').click();

        expect(document.documentElement.getAttribute('data-theme')).toBe('light');
        expect(localStorage.setItem).toHaveBeenCalledWith('theme', 'light');
    });

    test('closes the modal using the close control', () => {
        loadDashboard();

        document.getElementById('addNewBtn').click();
        document.querySelector('.close').click();

        expect(document.getElementById('addModal').style.display).toBe('none');
    });

    test('updates an existing application', () => {
        loadDashboard([{
            company: 'Example Corp',
            position: 'Developer',
            jobUrl: '',
            platform: 'Indeed',
            status: 'Pending',
            appliedDate: '2026-11-01'
        }]);

        document.querySelector('#applicationsBody button').click();

        expect(document.getElementById('addModal').style.display).toBe('block');
        expect(document.getElementById('company').value).toBe('Example Corp');

        expect(
            document.querySelector('.modal-header h2').textContent
        ).toBe('Update Application');

        document.getElementById('status').value = 'Interview';

        document.getElementById('addApplicationForm').dispatchEvent(
            new Event('submit', { bubbles: true, cancelable: true })
        );

        expect(applications[0].status).toBe('Interview');
        expect(applications).toHaveLength(1);
    });

    test('deletes an application after confirmation', () => {
        loadDashboard([{
            company: 'Example Corp',
            position: 'Developer',
            jobUrl: '',
            platform: 'Indeed',
            status: 'Pending',
            appliedDate: '2026-11-01'
        }]);

        const confirmSpy = jest.spyOn(window, 'confirm').mockReturnValue(true);

        document.querySelectorAll('#applicationsBody button')[1].click();

        expect(confirmSpy).toHaveBeenCalled();
        expect(applications).toHaveLength(0);

        confirmSpy.mockRestore();
    });

    test('changes the page size and updates pagination', () => {
        loadDashboard(
            Array.from({ length: 12 }, (_, index) => ({
                company: `Company ${index + 1}`,
                position: 'Developer',
                jobUrl: '',
                platform: 'LinkedIn',
                status: 'Pending',
                appliedDate: '2026-11-01'
            }))
        );

        const pageSize = document.getElementById('pageSize');
        pageSize.value = '5';
        pageSize.dispatchEvent(new Event('change', { bubbles: true }));

        expect(
            document.querySelectorAll('#applicationsBody tr')
        ).toHaveLength(5);

        expect(document.getElementById('pageInfo').textContent).toBe(
            'Page 1 of 3'
        );

        document.getElementById('nextPage').click();

        expect(document.getElementById('pageInfo').textContent).toBe(
            'Page 2 of 3'
        );
    });

    describe('CSV export', () => {
        let blobs;

        beforeEach(() => {
            blobs = [];
            URL.createObjectURL = jest.fn(blob => {
                blobs.push(blob);
                return 'blob:test';
            });
            URL.revokeObjectURL = jest.fn();
            jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
        });

        afterEach(() => jest.restoreAllMocks());

        const readBlob = blob => new Promise(resolve => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result);
            reader.readAsText(blob);
        });

        const application = {
            company: '=1+1',
            position: 'Dev, "Senior" #1',
            jobUrl: '',
            platform: 'LinkedIn',
            status: 'Applied',
            appliedDate: '2026-11-01'
        };

        test.each(['exportBtn', 'exportSelected'])('%s quotes fields and neutralises formulas', async (button) => {
            loadDashboard([application, { ...application, company: '  @SUM(A1)' }]);
            document.querySelectorAll('#applicationsBody .row-checkbox')[0].click();
            document.querySelectorAll('#applicationsBody .row-checkbox')[1].click();
            document.getElementById(button).click();

            const rows = (await readBlob(blobs[0])).split('\r\n');
            expect(rows).toEqual([
                'Company,Position,Applied Date,Platform,Job URL,Status',
                `"'=1+1","Dev, ""Senior"" #1","2026-11-01","LinkedIn","","Applied"`,
                `"'  @SUM(A1)","Dev, ""Senior"" #1","2026-11-01","LinkedIn","","Applied"`
            ]);
        });
    });

    test('stored values are never parsed as HTML and only http(s) URLs are linked', () => {
        const base = { company: 'A', position: 'B', platform: 'Other', appliedDate: '2026-11-01' };
        loadDashboard([
            { ...base, jobUrl: 'javascript:alert(1)', status: '<img src=x>' },
            { ...base, jobUrl: 'https://jobs.example/"><img src=x>', status: 'Applied' }
        ]);

        const body = document.getElementById('applicationsBody');
        expect(body.querySelector('img')).toBeNull();
        const links = body.querySelectorAll('a');
        expect(links).toHaveLength(1);
        expect(links[0].protocol).toBe('https:');
        expect(links[0].rel).toBe('noopener noreferrer');
        expect(body.querySelector('.status-badge').textContent).toBe('<img src=x>');
        expect(body.querySelector('.status-applied').textContent).toBe('Applied');
    });
});
