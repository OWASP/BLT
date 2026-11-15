import 'package:flutter_test/flutter_test.dart';
import 'package:blt/src/util/validators.dart';

void main() {
  group('validateEmail', () {
    test('returns error when value is null', () {
      final result = validateEmail(null);
      expect(result, 'Your email is required');
    });

    test('returns error when value is empty', () {
      final result = validateEmail('');
      expect(result, 'Your email is required');
    });

    test('returns error for invalid email formats', () {
      const invalidEmails = [
        'plainaddress',
        '#@%^%#\$@#\$@#.com',
        '@example.com',
        'Joe Smith <email@example.com>',
        'email.example.com',
        'email@example@example.com',
        'email@example',
        'email@example.c',
        'email @example.com',
      ];

      for (final email in invalidEmails) {
        final result = validateEmail(email);
        expect(result, 'Please provide a valid email address',
            reason: 'Failed for invalid email: $email');
      }
    });

    test('returns null for valid email formats', () {
      const validEmails = [
        'email@example.com',
        'firstname.lastname@example.com',
        'email@subdomain.example.com',
        'firstname+lastname@example.com',
        'email@[123.123.123.123]',
        '1234567890@example.com',
        'email@example-one.com',
        '_______@example.com',
        'email@example.name',
        'email@example.museum',
        'email@example.co.jp',
      ];

      for (final email in validEmails) {
        final result = validateEmail(email);
        expect(result, isNull, reason: 'Failed for valid email: $email');
      }
    });
  });

  group('validatePassword', () {
    const expectedErrorMessage =
        'Please provide a valid Password!\n'
        '1. Password length should be in range (8, 20)\n'
        '2. Password must contain at least a LowerCase Letter\n'
        '3. Password must contain at least a UpperCase Letter\n'
        '4. Password must contain at least a numerical digit\n'
        '5. Password must contain at least a special character \n'
        '(\$, @, #, %, !, *, ?, &)';

    test('returns error when value is null', () {
      final result = validatePassword(null);
      expect(result, 'Your Password is required');
    });

    test('returns error when value is empty', () {
      final result = validatePassword('');
      expect(result, 'Your Password is required');
    });

    test('returns error when password is too short (< 8 characters)', () {
      final result = validatePassword('Aa1@xyz');
      expect(result, expectedErrorMessage);
    });

    test('returns error when password is too long (> 20 characters)', () {
      final result = validatePassword('Aa1@abcdefghijklmnopqr');
      expect(result, expectedErrorMessage);
    });

    test('returns error when password lacks lowercase letter', () {
      final result = validatePassword('ABCDEF1@');
      expect(result, expectedErrorMessage);
    });

    test('returns error when password lacks uppercase letter', () {
      final result = validatePassword('abcdef1@');
      expect(result, expectedErrorMessage);
    });

    test('returns error when password lacks numerical digit', () {
      final result = validatePassword('Abcdefg@');
      expect(result, expectedErrorMessage);
    });

    test('returns error when password lacks special character', () {
      final result = validatePassword('Abcdefg1');
      expect(result, expectedErrorMessage);
    });

    test('returns error when password contains disallowed characters', () {
      final result = validatePassword('Password1^');
      expect(result, expectedErrorMessage);

      final resultWithSpace = validatePassword('Password 1@');
      expect(resultWithSpace, expectedErrorMessage);
    });

    test('returns null for valid passwords with each allowed special character', () {
      // Allowed special characters: @, $, !, %, *, #, ?, &
      final allowedSpecialCharPasswords = [
        'Password@1',
        'Password\$1',
        'Password!1',
        'Password%1',
        'Password*1',
        'Password#1',
        'Password?1',
        'Password&1',
      ];

      for (final password in allowedSpecialCharPasswords) {
        final result = validatePassword(password);
        expect(result, isNull,
            reason: 'Failed for valid password: $password');
      }
    });

    test('returns null for boundary length valid passwords (8 and 20 chars)', () {
      final minLengthPassword = 'Aa1@' + 'b' * 4; // 8 characters
      expect(minLengthPassword.length, 8);
      expect(validatePassword(minLengthPassword), isNull);

      final maxLengthPassword = 'Aa1@' + 'b' * 16; // 20 characters
      expect(maxLengthPassword.length, 20);
      expect(validatePassword(maxLengthPassword), isNull);
    });
  });
}
