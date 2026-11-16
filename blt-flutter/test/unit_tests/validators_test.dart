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

    group('returns error for invalid email formats', () {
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
        ' email@example.com', // leading whitespace
        'email@example.com ', // trailing whitespace
        'a..b@example.com', // consecutive dots
      ];

      for (final email in invalidEmails) {
        test('rejects "$email"', () {
          final result = validateEmail(email);
          expect(result, 'Please provide a valid email address');
        });
      }
    });

    group('returns null for valid email formats', () {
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
        test('accepts "$email"', () {
          final result = validateEmail(email);
          expect(result, isNull);
        });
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

    test('returns error when password is too short (7 characters, min - 1 boundary)', () {
      final tooShortPassword = 'Aa1@' + 'b' * 3; // 7 characters
      expect(tooShortPassword.length, 7);
      final result = validatePassword(tooShortPassword);
      expect(result, expectedErrorMessage);
    });

    test('returns error when password is too long (21 characters, max + 1 boundary)', () {
      final tooLongPassword = 'Aa1@' + 'b' * 17; // 21 characters
      expect(tooLongPassword.length, 21);
      final result = validatePassword(tooLongPassword);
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

    test('returns error for whitespace-only password (8 spaces)', () {
      final result = validatePassword('        ');
      expect(result, expectedErrorMessage);
    });

    group('returns error when password fails multiple rules simultaneously', () {
      test('fails when all lowercase (missing uppercase, digit, special char)', () {
        expect(validatePassword('abcdefgh'), expectedErrorMessage);
      });

      test('fails when all digits (missing lowercase, uppercase, special char)', () {
        expect(validatePassword('12345678'), expectedErrorMessage);
      });

      test('fails when all uppercase (missing lowercase, digit, special char)', () {
        expect(validatePassword('ABCDEFGH'), expectedErrorMessage);
      });

      test('fails when only special chars (missing lowercase, uppercase, digit)', () {
        expect(validatePassword('!@#\$%*?&'), expectedErrorMessage);
      });

      test('fails when too short despite having all character classes', () {
        expect(validatePassword('Aa1@'), expectedErrorMessage);
      });
    });

    group('returns null for valid passwords with each allowed special character', () {
      // Allowed special characters: @, $, !, %, *, #, ?, &
      const allowedSpecialCharPasswords = [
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
        test('accepts "$password"', () {
          final result = validatePassword(password);
          expect(result, isNull);
        });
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
