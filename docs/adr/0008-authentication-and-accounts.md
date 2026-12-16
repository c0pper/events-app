# Authentication and accounts

The system uses one identity model across the React Native app, React web portal, and Python API. Consumers can browse anonymously and must register to save Events or follow Venues. Sign-in methods are Apple, Google, and email+password. Email accounts require verification and password reset; social accounts may link by verified email.

Roles are consumer, venue_manager, and admin (a user may hold multiple roles). A Consumer may become a Venue Manager by creating or claiming a Venue (subject to admin approval). The system supports basic GDPR-friendly account actions (delete/export basics) and session revocation.
