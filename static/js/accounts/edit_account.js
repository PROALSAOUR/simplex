// كود التحكم بفورم تغيير بيانات المستخدم
document.addEventListener("DOMContentLoaded", () => {
    const accountForm = document.getElementById("edit_account_form");
    const usernameInput = document.getElementById("username");
    const feedback = document.getElementById("username-feedback");
    const checkUsernameUrl =  accountForm.dataset.checkUrl;
    const currentUserId = accountForm.dataset.currentUserId;
    const errorsDiv = accountForm.querySelector(".field-errors");
    let currentUsername = usernameInput.value;
    let isValidUsername = false;

    // التحقق من صلاحية المعرف أثناء الكتابة
    usernameInput.addEventListener("keyup", async function () {
        isValidUsername = await validateUsername(this, feedback, checkUsernameUrl, currentUserId);
    });
    // التعامل مع نتيجة الدالة الخاصة بتعديل بيانات الحساب
    accountForm.addEventListener("submit", function(event) {

        event.preventDefault(); 
        const formData = new FormData(accountForm);
        // إذا المستخدم لم يغيّر المعرف، اعتبره صالح تلقائيًا
        if (usernameInput.value === currentUsername) {
            isValidUsername = true;
        }
        if (!isValidUsername) {
            event.preventDefault();
            feedback.innerText = "الرجاء اختيار معَرف صالح اولاً .";
            feedback.style.color = "red";
            return;
        }

        fetch(accountForm.action, {
            method: "POST",
            body: formData,
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === "success") {
                errorsDiv.hidden = true;
                currentUsername = data.username;
                isValidUsername = true;
                showToast("success-toast", data.message);
            } else {
                errorsDiv.innerText = data.errors
                    ? Object.values(data.errors)
                        .flat()
                        .map(error => error.message)
                        .join(" ")
                    : data.message;

                errorsDiv.hidden = false;
            }
        })
        .catch(error => {
            errorsDiv.innerText = "حدث خطأ غير متوقع.";
            errorsDiv.hidden = false;
        });            
    });
});
// ====================================================================================

