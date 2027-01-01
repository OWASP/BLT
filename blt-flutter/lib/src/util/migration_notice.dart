import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:blt/src/util/endpoints/general_endpoints.dart';

const String migrationNotice =
    "BLT is moving to a new platform. You can report bugs as a guest; "
    "sign-in, leaderboards, companies, bug hunts and profiles are not "
    "available yet. Data from the old site will be back after the migration.";

String notAvailableYet(String feature) =>
    "$feature is not available yet in the app. Please use the BLT website.";

bool _migrationNoticeShown = false;

void showMigrationNoticeOnce(BuildContext context) {
  if (_migrationNoticeShown) return;
  _migrationNoticeShown = true;

  final messenger = ScaffoldMessenger.of(context);

  messenger.showMaterialBanner(
    MaterialBanner(
      content: const Text(migrationNotice),
      actions: [
        TextButton(
          onPressed: () {
            messenger.hideCurrentMaterialBanner();
          },
          child: const Text('Dismiss'),
        ),
      ],
    ),
  );
}

void showNotAvailableYet(BuildContext context, String feature) {
  final messenger = ScaffoldMessenger.of(context);

  messenger.clearSnackBars();
  messenger.showSnackBar(
    SnackBar(
      duration: const Duration(seconds: 8),
      content: Text(notAvailableYet(feature)),
      action: SnackBarAction(
        label: 'Open website',
        onPressed: () async {
          await launchUrl(
            Uri.parse(GeneralEndPoints.newSiteUrl),
            mode: LaunchMode.externalApplication,
          );
        },
      ),
    ),
  );
}
