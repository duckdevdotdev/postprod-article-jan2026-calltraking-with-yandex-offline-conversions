--- START OF FILE static/script.js ---

document.addEventListener("DOMContentLoaded", async function() {
  const urlParams = new URLSearchParams(window.location.search);
  const yclid = urlParams.get('yclid');

  // Функция форматирования: 79991112233 -> +7 (999) 111-22-33
  function formatPhone(phoneString) {
      if (!phoneString) return phoneString;
      const clean = phoneString.replace(/\D/g, '');
      const match = clean.match(/^(\d{1})(\d{3})(\d{3})(\d{2})(\d{2})$/);
      if (match) {
          return `+${match[1]} (${match[2]}) ${match[3]}-${match[4]}-${match[5]}`;
      }
      return phoneString;
  }

  // Работаем только если есть рекламная метка yclid
  if (yclid) {
      console.log("CallTracker: Обнаружен yclid=", yclid);

      let phone = sessionStorage.getItem('tracker_phone');

      // Если номера нет в сессии, просим у сервера
      if (!phone) {
          try {
              const response = await fetch('/api/assign_number', {
                  method: 'POST',
                  headers: {'Content-Type': 'application/json'},
                  body: JSON.stringify({ yclid: yclid })
              });
              const data = await response.json();
              if (data.phone) {
                  phone = data.phone;
                  sessionStorage.setItem('tracker_phone', phone);
                  console.log("CallTracker: Выдан номер", phone);
              }
          } catch (e) {
              console.error("Calltracker error", e);
          }
      } else {
          console.log("CallTracker: Номер взят из кэша", phone);
      }

      // Подмена в DOM
      if (phone) {
          const el = document.getElementById('header-phone');
          if (el) {
              // Красивый вывод для глаз
              el.innerText = formatPhone(phone);
              // Правильная ссылка для клика (tel:+7...)
              el.href = 'tel:+' + phone;
              // Добавляем класс для анимации (опционально)
              el.style.color = 'green';
          }
      }
  } else {
      console.log("CallTracker: Органический трафик (нет yclid). Показываем дефолтный номер.");
  }
});