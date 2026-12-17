import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:blt/src/util/migration_notice.dart';

void main() {
  const channel = MethodChannel('plugins.flutter.io/url_launcher');

  TestWidgetsFlutterBinding.ensureInitialized();

  group('Migration notice helpers', () {
    test('notAvailableYet returns the expected message', () {
      expect(
        notAvailableYet('Leaderboards'),
        'Leaderboards is not available yet in the app. Please use the BLT website.',
      );
    });

    testWidgets('shows SnackBar with website action', (tester) async {
      tester.view.physicalSize = const Size(800, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      MethodCall? receivedCall;

      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, (call) async {
        receivedCall = call;
        return true;
      });

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Builder(
              builder: (context) => ElevatedButton(
                onPressed: () {
                  showNotAvailableYet(context, 'Leaderboards');
                },
                child: const Text('Show notice'),
              ),
            ),
          ),
        ),
      );

      await tester.tap(find.text('Show notice'));
      await tester.pumpAndSettle();

      expect(
        find.text(
          'Leaderboards is not available yet in the app. Please use the BLT website.',
        ),
        findsOneWidget,
      );

      final snackBar = tester.widget<SnackBar>(
        find.byType(SnackBar),
      );

      expect(snackBar.duration, const Duration(seconds: 8));
      expect(snackBar.action?.label, 'Open website');

      await tester.tap(find.text('Open website'));
      await tester.pump();

      expect(receivedCall, isNotNull);
      expect(receivedCall!.method, 'launch');
      expect(
        (receivedCall!.arguments as Map)['url'],
        'https://next.owaspblt.org/',
      );

      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, null);
    });
  });
}
