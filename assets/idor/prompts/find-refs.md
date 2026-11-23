# Step 1: find the object references

Read the request handlers in the code below. Find every place the code fetches or changes
a stored object using a key that the request controls: a path segment, a query parameter,
a POST field, a cookie, a REST route parameter, or an AJAX action argument.

Output one row per object reference:

| handler | file:line | object type | key, and where it comes from |

Rules:
- Quote file:line that exist in the code below.
- Include a reference even when a check might guard it; later steps decide that.
- If you find none, say "none found".
- Invent nothing.
