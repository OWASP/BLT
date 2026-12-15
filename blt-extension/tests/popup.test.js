const fs = require('fs');
const path = require('path');

describe('Popup functionality', () => {
    beforeEach(() => {
        jest.resetModules();

        const html = fs.readFileSync(
            path.join(__dirname, '../popup.html'),
            'utf8'
        );

        const body = html.match(/<body[^>]*>([\s\S]*)<\/body>/i)[1];
        document.body.innerHTML = body;

        require('../popup.js');
    });

    test('loads the actual popup buttons from popup.html', () => {
        expect(document.getElementById('screenshotBtn')).not.toBeNull();
        expect(document.getElementById('jobTrackingBtn')).not.toBeNull();
        expect(document.getElementById('runScanBtn')).not.toBeNull();
    });

    test('clicking screenshot sends a message and closes the popup', () => {
        document.getElementById('screenshotBtn').click();

        expect(chrome.runtime.sendMessage).toHaveBeenCalledWith({
            action: 'takeScreenshot'
        });

        expect(window.close).toHaveBeenCalled();
    });

    test('clicking job tracking opens the dashboard and closes the popup', () => {
        document.getElementById('jobTrackingBtn').click();

        expect(chrome.runtime.getURL).toHaveBeenCalledWith('jobtracking.html');

        expect(chrome.tabs.create).toHaveBeenCalledWith({
            url: 'chrome-extension://test-id/jobtracking.html'
        });

        expect(window.close).toHaveBeenCalled();
    });

    test('clicking trademark scanner sends a message to the active tab', () => {
        document.getElementById('runScanBtn').click();

        expect(chrome.tabs.query).toHaveBeenCalledWith(
            { active: true, currentWindow: true },
            expect.any(Function)
        );

        expect(chrome.tabs.sendMessage).toHaveBeenCalledWith(1, {
            action: 'RUN_TRADEMARK_SCAN'
        });
    });
});