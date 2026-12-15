describe('Background message handling', () => {
    let messageListener;

    beforeEach(() => {
        jest.resetModules();

        require('../background.js');

        expect(chrome.runtime.onMessage.addListener).toHaveBeenCalled();

        messageListener =
            chrome.runtime.onMessage.addListener.mock.calls[0][0];
    });

    test('responds when trademark search is requested', () => {
        const sendResponse = jest.fn();

        const result = messageListener(
            { type: 'CHECK_TRADEMARK' },
            {},
            sendResponse
        );

        expect(sendResponse).toHaveBeenCalledWith({
            ok: false,
            error: expect.stringContaining('Trademark search is not available yet')
        });

        expect(result).toBe(false);
    });

    test('captures the visible tab and downloads the screenshot', () => {
        messageListener(
            { action: 'takeScreenshot' },
            {},
            jest.fn()
        );

        expect(chrome.tabs.captureVisibleTab).toHaveBeenCalledWith(
            null,
            { format: 'png' },
            expect.any(Function)
        );

        expect(chrome.downloads.download).toHaveBeenCalledWith({
            url: 'data:image/png;base64,mock-screenshot-data',
            filename: 'screenshot.png'
        });
    });

    test('does not respond to an unrelated message', () => {
        const sendResponse = jest.fn();

        messageListener(
            { action: 'UNKNOWN_ACTION' },
            {},
            sendResponse
        );

        expect(sendResponse).not.toHaveBeenCalled();
        expect(chrome.tabs.captureVisibleTab).not.toHaveBeenCalled();
    });
});