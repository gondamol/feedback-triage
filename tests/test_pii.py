from __future__ import annotations

from feedback_triage.pii import leaked, scrub


def test_phone_and_email():
    s = scrub("Call me on 0712 345 678 or +254 722-111-222, mail jane@example.org")
    assert "0712" not in s.text and "722" not in s.text and "jane@" not in s.text
    assert s.text.count("[PHONE]") == 2


def test_names_from_list_cue_and_roster():
    s = scrub("Naitwa Kerubo. Nurse Otieno was kind, and Akinyi helped me.", known_names=["Kerubo"])
    assert "Kerubo" not in s.text and "Otieno" not in s.text and "Akinyi" not in s.text


def test_cue_catches_unlisted_name():
    s = scrub("Mama Nyaboke alinisaidia sana.")
    assert "Nyaboke" not in s.text


def test_institutions_and_villages():
    s = scrub(
        "I left Kobala Primary School. We went to Ndiru Health Centre from kijiji cha Kanyango."
    )
    assert "Kobala" not in s.text and "Ndiru" not in s.text and "Kanyango" not in s.text


def test_study_area_kept():
    s = scrub("Here in Homa Bay and Kisumu the clinics are far.")
    assert s.text == "Here in Homa Bay and Kisumu the clinics are far."


def test_leaked_reports_what_remains():
    assert leaked("Nyaboke went home", ["Nyaboke", "Kobala"]) == ["Nyaboke"]


def test_v2_self_intro_place_after_preposition_and_lowercase_facility():
    s = scrub("Nyaboke hapa. We meet in Ogongo, and the Okumu dispensary is far.")
    assert "Nyaboke" not in s.text and "Ogongo" not in s.text and "Okumu" not in s.text


def test_v2_keeps_common_capitalised_words():
    s = scrub("I was in Form Two in March, and we speak in English.")
    assert s.text == "I was in Form Two in March, and we speak in English."


def test_national_id_and_mpesa_code():
    s = scrub("Namba ya ID 23456789, nilituma pesa code SBK3XY7Q2M jana.")
    assert "23456789" not in s.text and "SBK3XY7Q2M" not in s.text
